"""audiodoc.py - Audio -> Word (.docx) using faster-whisper (runs on your own server, no API key).

POST /audio-to-doc               -> {"job_id": "..."}   (starts a background job)
GET  /audio-to-doc/status/{id}   -> {"status": queued|working|done|error, "progress": 0..1, "error": "..."}
GET  /audio-to-doc/file/{id}     -> the .docx

Settings (environment variables, all optional):
  WHISPER_MODEL   small (default) | base | medium | large-v3     (bigger = more accurate, slower, more RAM)
  WHISPER_BEAM    5 (default)  - lower (1-2) is faster
  AUDIO_MAX_MB    100          - upload limit
  AUDIO_MAX_MIN   60           - longest recording accepted, in minutes
"""
import os
import re
import time
import uuid
import threading

from fastapi import APIRouter, UploadFile, File, Form, HTTPException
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
LANGS = {"auto": None, "mr": "mr", "hi": "hi", "en": "en"}
LANG_NAMES = {"mr": "Marathi", "hi": "Hindi", "en": "English"}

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


def _stamp(sec: float) -> str:
    sec = int(sec)
    h, m, s = sec // 3600, sec % 3600 // 60, sec % 60
    return f"{h:d}:{m:02d}:{s:02d}" if h else f"{m:02d}:{s:02d}"


def build_docx(path, title, segments, lang_code, duration, timestamps):
    doc = Document()
    normal = doc.styles["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(12)
    rf = normal.element.get_or_add_rPr().get_or_add_rFonts()
    rf.set(qn("w:cs"), "Mangal")             # Devanagari (Marathi / Hindi) text
    rf.set(qn("w:hAnsi"), "Calibri")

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


def _run(job_id, src, lang, timestamps, title):
    job = JOBS[job_id]
    out = os.path.join(OUTPUT_DIR, f"{job_id}.docx")
    try:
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
        _rm(src)
        job["t"] = time.time()


@router.post("/audio-to-doc")
def start_job(file: UploadFile = File(...), language: str = Form("auto"), timestamps: str = Form("no")):
    _purge_old()
    name = file.filename or ""
    base, ext = os.path.splitext(name)
    if ext.lower() not in EXTS:
        raise HTTPException(400, "Unsupported file. Use MP3, WAV, M4A, AAC, OGG, FLAC or similar.")
    if language not in LANGS:
        raise HTTPException(400, "Unsupported language.")

    job_id = str(uuid.uuid4())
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
    with _jobs_lock:
        JOBS[job_id] = {"status": "queued", "progress": 0.0, "error": "", "path": None,
                        "name": f"{title}.docx", "t": time.time()}
    threading.Thread(target=_run, args=(job_id, src, language, timestamps == "yes", title), daemon=True).start()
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
