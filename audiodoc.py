"""audiodoc.py - Audio -> Word (.docx) using faster-whisper (runs on your own server, no API key).

POST /audio-to-doc               -> {"job_id": "..."}   (starts a background job)
GET  /audio-to-doc/status/{id}   -> {"status": queued|working|done|error, "progress": 0..1, "error": "..."}
GET  /audio-to-doc/file/{id}     -> the .docx

POST accepts either an uploaded `file` (also microphone recordings) or a `url` (direct audio link, or a video-site link via yt-dlp).

Settings (environment variables, all optional):
  WHISPER_MODEL   small (default) | base | medium | large-v3     (bigger = more accurate, slower, more RAM)
  WHISPER_BEAM    5 (default)  - lower (1-2) is faster
  AUDIO_MAX_MB    100          - upload limit
  AUDIO_MAX_MIN   60           - longest recording accepted, in minutes
"""
import os
import re
import glob
import socket
import ipaddress
import time
import uuid
import threading
from urllib.parse import urlparse, urljoin, unquote

import httpx

from io import BytesIO

from fastapi import APIRouter, UploadFile, File, Form, HTTPException, Response
from fastapi.responses import FileResponse
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Pt

router = APIRouter()

UPLOAD_DIR = "temp_uploads"
OUTPUT_DIR = "outputs"
os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(OUTPUT_DIR, exist_ok=True)

EXTS = {".mp3", ".wav", ".m4a", ".aac", ".ogg", ".oga", ".opus", ".flac", ".wma", ".webm", ".mp4", ".mpeg", ".mpga"}
MODEL_NAME = os.getenv("WHISPER_MODEL", "small")
BEAM = int(os.getenv("WHISPER_BEAM", "5"))
MAX_BYTES = int(os.getenv("AUDIO_MAX_MB", "100")) * 1024 * 1024
MAX_SECONDS = int(os.getenv("AUDIO_MAX_MIN", "60")) * 60
KEEP_SECONDS = 30 * 60                      # finished files are deleted after 30 minutes
LANG_NAMES = {'af': 'Afrikaans', 'am': 'Amharic', 'ar': 'Arabic', 'as': 'Assamese', 'az': 'Azerbaijani', 'ba': 'Bashkir', 'be': 'Belarusian', 'bg': 'Bulgarian', 'bn': 'Bengali', 'bo': 'Tibetan', 'br': 'Breton', 'bs': 'Bosnian', 'ca': 'Catalan', 'cs': 'Czech', 'cy': 'Welsh', 'da': 'Danish', 'de': 'German', 'el': 'Greek', 'en': 'English', 'es': 'Spanish', 'et': 'Estonian', 'eu': 'Basque', 'fa': 'Persian', 'fi': 'Finnish', 'fo': 'Faroese', 'fr': 'French', 'gl': 'Galician', 'gu': 'Gujarati', 'ha': 'Hausa', 'haw': 'Hawaiian', 'he': 'Hebrew', 'hi': 'Hindi', 'hr': 'Croatian', 'ht': 'Haitian Creole', 'hu': 'Hungarian', 'hy': 'Armenian', 'id': 'Indonesian', 'is': 'Icelandic', 'it': 'Italian', 'ja': 'Japanese', 'jw': 'Javanese', 'ka': 'Georgian', 'kk': 'Kazakh', 'km': 'Khmer', 'kn': 'Kannada', 'ko': 'Korean', 'la': 'Latin', 'lb': 'Luxembourgish', 'ln': 'Lingala', 'lo': 'Lao', 'lt': 'Lithuanian', 'lv': 'Latvian', 'mg': 'Malagasy', 'mi': 'Maori', 'mk': 'Macedonian', 'ml': 'Malayalam', 'mn': 'Mongolian', 'mr': 'Marathi', 'ms': 'Malay', 'mt': 'Maltese', 'my': 'Burmese', 'ne': 'Nepali', 'nl': 'Dutch', 'nn': 'Nynorsk', 'no': 'Norwegian', 'oc': 'Occitan', 'pa': 'Punjabi', 'pl': 'Polish', 'ps': 'Pashto', 'pt': 'Portuguese', 'ro': 'Romanian', 'ru': 'Russian', 'sa': 'Sanskrit', 'sd': 'Sindhi', 'si': 'Sinhala', 'sk': 'Slovak', 'sl': 'Slovenian', 'sn': 'Shona', 'so': 'Somali', 'sq': 'Albanian', 'sr': 'Serbian', 'su': 'Sundanese', 'sv': 'Swedish', 'sw': 'Swahili', 'ta': 'Tamil', 'te': 'Telugu', 'tg': 'Tajik', 'th': 'Thai', 'tk': 'Turkmen', 'tl': 'Tagalog', 'tr': 'Turkish', 'tt': 'Tatar', 'uk': 'Ukrainian', 'ur': 'Urdu', 'uz': 'Uzbek', 'vi': 'Vietnamese', 'yi': 'Yiddish', 'yo': 'Yoruba', 'zh': 'Chinese', 'yue': 'Cantonese'}
LANGS = {"auto": None, **{code: code for code in LANG_NAMES}}   # every language Whisper supports

JOBS: dict = {}
_jobs_lock = threading.Lock()
_one_at_a_time = threading.Semaphore(1)     # transcription is CPU/RAM heavy
_model = None
_model_lock = threading.Lock()


def get_model():
    global _model
    with _model_lock:
        if _model is None:
            from faster_whisper import WhisperModel
            _model = WhisperModel(MODEL_NAME, device="cpu", compute_type="int8")
        return _model


def _rm(*paths):
    for p in paths:
        try:
            if p and os.path.exists(p):
                os.remove(p)
        except Exception:
            pass


def _purge_old():
    now = time.time()
    with _jobs_lock:
        old = [k for k, j in JOBS.items() if now - j["t"] > KEEP_SECONDS and j["status"] in ("done", "error")]
        for k in old:
            _rm(JOBS[k].get("path"))
            JOBS.pop(k, None)


# ---------------------------------------------------------------- audio from a link
CTYPE_EXT = {"audio/mpeg": ".mp3", "audio/mp3": ".mp3", "audio/wav": ".wav", "audio/x-wav": ".wav", "audio/wave": ".wav",
             "audio/mp4": ".m4a", "audio/x-m4a": ".m4a", "audio/aac": ".aac", "audio/ogg": ".ogg", "application/ogg": ".ogg",
             "audio/webm": ".webm", "video/webm": ".webm", "video/mp4": ".mp4", "audio/flac": ".flac", "audio/opus": ".opus"}


def _check_public(url: str):
    """Refuse links that point at private / internal addresses (SSRF protection)."""
    p = urlparse(url)
    if p.scheme not in ("http", "https") or not p.hostname:
        raise ValueError("Please paste a full link starting with http:// or https://")
    try:
        infos = socket.getaddrinfo(p.hostname, p.port or (443 if p.scheme == "https" else 80))
    except OSError:
        raise ValueError("That website could not be found. Check the link.")
    for info in infos:
        if not ipaddress.ip_address(info[4][0]).is_global:
            raise ValueError("That link is not allowed.")


def _direct(url: str, base: str):
    """Download a direct audio/video file. Returns (path, title), or None when the link is a web page."""
    cur, deadline = url, time.time() + 600
    with httpx.Client(timeout=30, follow_redirects=False, headers={"User-Agent": "Mozilla/5.0 (SKAIDOC)"}) as c:
        for _ in range(6):
            _check_public(cur)
            with c.stream("GET", cur) as r:
                if r.is_redirect and r.headers.get("location"):
                    cur = urljoin(cur, r.headers["location"])
                    continue
                if r.status_code != 200:
                    raise ValueError(f"The link could not be opened (error {r.status_code}).")
                ctype = r.headers.get("content-type", "").split(";")[0].strip().lower()
                ext = os.path.splitext(urlparse(cur).path)[1].lower()
                if ctype.startswith("text/") or ctype in ("application/xhtml+xml", "application/json"):
                    return None                                   # a web page: let yt-dlp try
                media = ctype.startswith(("audio/", "video/")) or ctype in ("application/ogg", "application/octet-stream") or ext in EXTS
                if not media:
                    raise ValueError("That link is not an audio or video file.")
                if ext not in EXTS:
                    ext = CTYPE_EXT.get(ctype, ".mp3")
                path, size = base + ext, 0
                try:
                    with open(path, "wb") as f:
                        for chunk in r.iter_bytes(1024 * 1024):
                            size += len(chunk)
                            if size > MAX_BYTES:
                                raise ValueError(f"The file is too large (limit {MAX_BYTES // 1048576} MB).")
                            if time.time() > deadline:
                                raise ValueError("Downloading took too long.")
                            f.write(chunk)
                except Exception:
                    _rm(path)
                    raise
                title = unquote(os.path.splitext(os.path.basename(urlparse(cur).path))[0]) or "Transcript"
                return path, title
    raise ValueError("The link redirects too many times.")


def _ytdlp(url: str, base: str):
    try:
        import yt_dlp
    except ImportError:
        raise ValueError("Links to video sites are not enabled on this server. Use a direct link to an audio file.")
    opts = {
        "format": "bestaudio/best", "outtmpl": base + ".%(ext)s", "noplaylist": True,
        "quiet": True, "no_warnings": True, "socket_timeout": 30, "max_filesize": MAX_BYTES,
        "allowed_extractors": ["default", "-generic"],            # only known sites, never arbitrary pages
        "match_filter": yt_dlp.utils.match_filter_func(f"duration <= {MAX_SECONDS}"),
    }
    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(url, download=True)
    except Exception:
        raise ValueError("Could not get audio from this link. Some websites block servers. "
                         "Download the audio yourself and upload it instead.")
    files = glob.glob(glob.escape(base) + ".*")
    if not info or not files:
        raise ValueError("This link is longer than the limit or has no audio that can be downloaded.")
    return files[0], (info.get("title") or "Transcript")


def fetch_audio(url: str, base: str):
    _check_public(url)
    got = _direct(url, base)
    if got is None:
        got = _ytdlp(url, base)
    return got


def _stamp(sec: float) -> str:
    sec = int(sec)
    h, m, s = sec // 3600, sec % 3600 // 60, sec % 60
    return f"{h:d}:{m:02d}:{s:02d}" if h else f"{m:02d}:{s:02d}"


def _new_doc():
    doc = Document()
    normal = doc.styles["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(12)
    rf = normal.element.get_or_add_rPr().get_or_add_rFonts()
    rf.set(qn("w:cs"), "Mangal")             # Devanagari (Marathi / Hindi) text
    rf.set(qn("w:hAnsi"), "Calibri")
    return doc


def build_docx(path, title, segments, lang_code, duration, timestamps):
    doc = _new_doc()

    doc.add_heading(title, level=1)
    meta = doc.add_paragraph()
    r = meta.add_run(f"Language: {LANG_NAMES.get(lang_code, lang_code or 'Unknown')}   |   Length: {_stamp(duration)}")
    r.italic = True
    r.font.size = Pt(10)

    # group segments into readable paragraphs: new paragraph on a pause or when too long
    paras, cur, cur_start, last_end = [], [], 0.0, 0.0
    for start, end, text in segments:
        text = text.strip()
        if not text:
            continue
        if cur and (start - last_end > 2.0 or sum(len(t) for t in cur) > 600):
            paras.append((cur_start, " ".join(cur))); cur = []
        if not cur:
            cur_start = start
        cur.append(text); last_end = end
    if cur:
        paras.append((cur_start, " ".join(cur)))

    if not paras:
        doc.add_paragraph("No speech was detected in this recording.")
    for start, text in paras:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        if timestamps:
            t = p.add_run(f"[{_stamp(start)}] ")
            t.bold = True
        p.add_run(text)
    doc.save(path)


def _run(job_id, src, url, lang, timestamps, title):
    job = JOBS[job_id]
    out = os.path.join(OUTPUT_DIR, f"{job_id}.docx")
    try:
        if url:
            job["status"] = "downloading"
            src, got = fetch_audio(url, os.path.join(UPLOAD_DIR, job_id))
            title = re.sub(r'[\\/:*?"<>|]+', " ", got).strip()[:80] or "Transcript"
            job["name"] = f"{title}.docx"
        with _one_at_a_time:
            job["status"] = "working"
            seg_iter, info = get_model().transcribe(
                src, language=LANGS.get(lang), beam_size=BEAM, vad_filter=True
            )
            duration = float(info.duration or 0)
            if duration > MAX_SECONDS:
                raise ValueError(f"Recording is too long (limit {MAX_SECONDS // 60} minutes).")
            segs = []
            for s in seg_iter:
                segs.append((s.start, s.end, s.text))
                if duration:
                    job["progress"] = min(0.99, s.end / duration)
            build_docx(out, title, segs, info.language, duration, timestamps)
        job["path"], job["status"], job["progress"] = out, "done", 1.0
    except Exception as e:
        job["status"], job["error"] = "error", str(e) or "Transcription failed."
        _rm(out)
    finally:
        for leftover in glob.glob(glob.escape(os.path.join(UPLOAD_DIR, job_id)) + "*"):
            _rm(leftover)
        job["t"] = time.time()


@router.post("/audio-to-doc")
def start_job(file: UploadFile = File(None), url: str = Form(""), language: str = Form("auto"), timestamps: str = Form("no")):
    _purge_old()
    if language not in LANGS:
        raise HTTPException(400, "Unsupported language.")
    url = (url or "").strip()
    job_id = str(uuid.uuid4())
    src, title = None, "Transcript"

    if url:
        if len(url) > 2000 or not url.lower().startswith(("http://", "https://")):
            raise HTTPException(400, "Please paste a full link starting with http:// or https://")
    elif file is not None and file.filename is not None:
        base, ext = os.path.splitext(file.filename)
        if ext.lower() not in EXTS:
            raise HTTPException(400, "Unsupported file. Use MP3, WAV, M4A, AAC, OGG, FLAC or similar.")
        src = os.path.join(UPLOAD_DIR, f"{job_id}{ext.lower()}")
        size = 0
        try:
            with open(src, "wb") as buf:
                while True:
                    chunk = file.file.read(1024 * 1024)
                    if not chunk:
                        break
                    size += len(chunk)
                    if size > MAX_BYTES:
                        raise HTTPException(413, f"File too large (limit {MAX_BYTES // 1048576} MB).")
                    buf.write(chunk)
        except HTTPException:
            _rm(src); raise
        except Exception as e:
            _rm(src); raise HTTPException(500, f"Upload failed: {e}")
        title = (base or "Transcript").strip()
    else:
        raise HTTPException(400, "Please upload an audio file, record one, or paste a link.")

    with _jobs_lock:
        JOBS[job_id] = {"status": "queued", "progress": 0.0, "error": "", "path": None,
                        "name": f"{title}.docx", "t": time.time()}
    threading.Thread(target=_run, args=(job_id, src, url, language, timestamps == "yes", title), daemon=True).start()
    return {"job_id": job_id}


def _job(job_id):
    j = JOBS.get(job_id)
    if not j:
        raise HTTPException(404, "This job has expired. Please upload the audio again.")
    return j


@router.get("/audio-to-doc/status/{job_id}")
def status(job_id: str):
    j = _job(job_id)
    return {"status": j["status"], "progress": round(j["progress"], 3), "error": j["error"]}


@router.get("/audio-to-doc/file/{job_id}")
def download(job_id: str):
    j = _job(job_id)
    if j["status"] != "done" or not j["path"] or not os.path.exists(j["path"]):
        raise HTTPException(409, "The document is not ready yet.")
    return FileResponse(
        j["path"], filename=j["name"],
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    )


# ---------------------------------------------------------------- live speech text -> Word
@router.post("/text-to-doc")
def text_to_doc(text: str = Form(""), title: str = Form("Speech to text")):
    """Turns text (from the Speech to Text tab) into a Word file. Nothing is stored."""
    text = text.strip()
    if not text:
        raise HTTPException(400, "There is no text to download.")
    if len(text) > 300_000:
        raise HTTPException(413, "The text is too long.")
    doc = _new_doc()
    doc.add_heading((title or "Speech to text").strip()[:100], level=1)
    for line in text.replace("\r\n", "\n").split("\n"):
        doc.add_paragraph(line)
    buf = BytesIO()
    doc.save(buf)
    return Response(
        content=buf.getvalue(),
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers={"Content-Disposition": 'attachment; filename="speech-to-text.docx"'},
    )
