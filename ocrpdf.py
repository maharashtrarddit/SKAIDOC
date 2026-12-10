import os
import re
import math
import uuid
import traceback

from fastapi import APIRouter, UploadFile, File, Form, HTTPException, BackgroundTasks
from fastapi.responses import FileResponse

try:
    import pymupdf as fitz  # PyMuPDF (newer name)
except ImportError:  # pragma: no cover
    import fitz  # PyMuPDF (older name)

router = APIRouter()

UPLOAD_DIR = "temp_uploads"
OUTPUT_DIR = "outputs"
os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(OUTPUT_DIR, exist_ok=True)

MAX_BYTES = 50 * 1024 * 1024
MAX_OCR_PAGES = 40                 # pages that really need reading, per request
MAX_PIXELS = 36_000_000            # keeps one page's picture to a sensible memory size
DPI = {"standard": 200, "high": 300}
HAS_TEXT = 20                      # a page with at least this many letters already has a text layer
LANG_RE = re.compile(r"^[a-z_]{3,12}(\+[a-z_]{3,12}){0,3}$")


def cleanup_files(*paths: str):
    for p in paths:
        try:
            if os.path.exists(p):
                os.remove(p)
        except Exception:
            pass


def tessdata_dir():
    """Folder with the Tesseract language files, or None when OCR is not installed on this server."""
    path = None
    try:
        path = fitz.get_tessdata()
    except Exception:
        path = None
    if not path:
        path = os.environ.get("TESSDATA_PREFIX")
    return path if path and os.path.isdir(path) else None


def _num(token: str, total: int) -> int:
    t = token.strip().lower()
    if t in ("last", "end"):
        return total
    if t in ("first", "start"):
        return 1
    if not t.isdigit():
        raise HTTPException(status_code=400, detail=f"\u201c{token.strip()}\u201d is not a page number. Use numbers like 2-5, 1, 3, 7 or the words odd and even.")
    return int(t)


def parse_pages(spec: str, total: int):
    """'' / 'all' -> every page; 'odd' / 'even'; '1, 3, 5-7, last' -> those pages. Returns sorted zero-based indexes."""
    spec = (spec or "").replace("\u2013", "-").replace("\u2014", "-").replace(";", ",").strip()
    low = spec.lower()
    if not spec or low == "all":
        return list(range(total))
    if low == "odd":
        return list(range(0, total, 2))
    if low == "even":
        return list(range(1, total, 2))
    spec = re.sub(r"\s*-\s*", "-", spec)
    seen = set()
    for part in spec.split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            a, _, b = part.partition("-")
            start, end = _num(a, total), _num(b, total)
            if start > end:
                raise HTTPException(status_code=400, detail=f"The range {part} goes backwards. Write it as {end}-{start}.")
            rng = range(start, end + 1)
        else:
            rng = [_num(part, total)]
        for n in rng:
            if n < 1 or n > total:
                raise HTTPException(status_code=400, detail=f"Page {n} does not exist. This PDF has {total} page{'s' if total != 1 else ''}.")
            seen.add(n - 1)
    if not seen:
        raise HTTPException(status_code=400, detail="Please type the pages to read, or leave the box empty for all pages.")
    return sorted(seen)


@router.post("/ocr-pdf")
def ocr_pdf(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    language: str = Form("eng"),
    quality: str = Form("standard"),
    pages: str = Form(""),
):
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported.")
    language = (language or "eng").strip().lower()
    if not LANG_RE.match(language):
        raise HTTPException(status_code=400, detail="Please choose a language.")
    dpi = DPI.get(quality, DPI["standard"])

    tessdata = tessdata_dir()
    if tessdata is None:
        raise HTTPException(
            status_code=503,
            detail="Text recognition (Tesseract) is not installed on the server yet. Install Tesseract OCR and restart the server.",
        )
    for part in language.split("+"):
        if not os.path.exists(os.path.join(tessdata, part + ".traineddata")):
            raise HTTPException(
                status_code=503,
                detail=f"The language data \u201c{part}\u201d is not installed on the server. Add {part}.traineddata to the Tesseract tessdata folder and try again.",
            )

    job_id = str(uuid.uuid4())
    base = os.path.splitext(os.path.basename(file.filename))[0] or "document"
    in_path = os.path.join(UPLOAD_DIR, f"{job_id}_ocr_in.pdf")
    out_path = os.path.join(OUTPUT_DIR, f"{job_id}_ocr.pdf")
    src = out = None

    try:
        size = 0
        with open(in_path, "wb") as buf:
            while True:
                chunk = file.file.read(1024 * 1024)
                if not chunk:
                    break
                size += len(chunk)
                if size > MAX_BYTES:
                    raise HTTPException(status_code=413, detail="This PDF is larger than 50 MB.")
                buf.write(chunk)

        try:
            src = fitz.open(in_path)
        except Exception:
            raise HTTPException(status_code=400, detail="This file could not be opened. It may be damaged. Try Repair PDF first.")
        if src.needs_pass:
            raise HTTPException(status_code=400, detail="This PDF is password protected. Unlock it first, then try again.")

        total = src.page_count
        wanted = set(parse_pages(pages, total))
        todo = [i for i in sorted(wanted) if len(src[i].get_text("text").strip()) < HAS_TEXT]
        if not todo:
            raise HTTPException(status_code=400, detail="These pages already contain text, so there is nothing to read. Search and copy should already work in them.")
        if len(todo) > MAX_OCR_PAGES:
            raise HTTPException(
                status_code=400,
                detail=f"{len(todo)} pages need reading, and the limit is {MAX_OCR_PAGES} at a time. Type a page range such as 1-{MAX_OCR_PAGES} in \u201cPages to read\u201d, then run it again for the rest.",
            )

        out = fitz.open()
        todo_set = set(todo)
        read = 0
        for i in range(total):
            page = src[i]
            if i not in todo_set:
                out.insert_pdf(src, from_page=i, to_page=i)              # pages that need no reading stay exactly as they were
                continue
            use = dpi
            px = page.rect.width * page.rect.height * (use / 72.0) ** 2
            if px > MAX_PIXELS:
                use = max(72, int(use * math.sqrt(MAX_PIXELS / px)))
            pix = page.get_pixmap(dpi=use, alpha=False)                  # the page as the reader sees it
            data = pix.pdfocr_tobytes(compress=True, language=language, tessdata=tessdata)
            one = fitz.open("pdf", data)
            out.insert_pdf(one)
            one.close()
            read += 1
        out.save(out_path, deflate=True, garbage=3)

        words = sum(len(out[i].get_text("words")) for i in todo)
        background_tasks.add_task(cleanup_files, out_path)
        kept = total - read
        note = f"Read {read} page{'s' if read != 1 else ''} and found {words} words."
        if kept:
            note += f" {kept} other page{'s were' if kept != 1 else ' was'} left as it was."
        if words == 0:
            note = f"Read {read} page{'s' if read != 1 else ''}, but no text was found. Check the language, or try High quality."
        return FileResponse(
            path=out_path,
            filename=f"{base}_ocr.pdf",
            media_type="application/pdf",
            headers={"X-Note": note, "X-Output-Count": "1"},
        )
    except HTTPException:
        cleanup_files(out_path)
        raise
    except Exception as e:
        traceback.print_exc()
        cleanup_files(out_path)
        raise HTTPException(status_code=500, detail=f"Could not read the PDF ({type(e).__name__}). Please try again.")
    finally:
        for d in (out, src):
            try:
                if d is not None:
                    d.close()
            except Exception:
                pass
        cleanup_files(in_path)
