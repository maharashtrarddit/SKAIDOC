import os
import re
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
ANGLES = {"90": 90, "180": 180, "270": 270}


def cleanup_files(*paths: str):
    for p in paths:
        try:
            if os.path.exists(p):
                os.remove(p)
        except Exception:
            pass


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
        raise HTTPException(status_code=400, detail="Please type the pages to turn, or leave the box empty for all pages.")
    return sorted(seen)


@router.post("/rotate-pdf")
def rotate_pdf(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    angle: str = Form("90"),
    pages: str = Form(""),
):
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported.")
    turn = ANGLES.get(angle)
    if turn is None:
        raise HTTPException(status_code=400, detail="Please choose how far to turn the pages.")

    job_id = str(uuid.uuid4())
    base = os.path.splitext(os.path.basename(file.filename))[0] or "document"
    in_path = os.path.join(UPLOAD_DIR, f"{job_id}_rotate_in.pdf")
    out_path = os.path.join(OUTPUT_DIR, f"{job_id}_rotated.pdf")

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
            doc = fitz.open(in_path)
        except Exception:
            raise HTTPException(status_code=400, detail="This file could not be opened. It may be damaged.")
        if doc.needs_pass:
            doc.close()
            raise HTTPException(status_code=400, detail="This PDF is password protected. Unlock it first, then try again.")

        targets = parse_pages(pages, doc.page_count)
        for idx in targets:
            page = doc[idx]
            page.set_rotation((page.rotation + turn) % 360)        # clockwise, on top of any turn the page already has
        doc.save(out_path, deflate=True, garbage=3)
        doc.close()

        background_tasks.add_task(cleanup_files, in_path, out_path)
        return FileResponse(
            path=out_path,
            filename=f"{base}_rotated.pdf",
            media_type="application/pdf",
            headers={"X-Note": f"{len(targets)} page{'s' if len(targets) != 1 else ''} turned.", "X-Output-Count": "1"},
        )
    except HTTPException:
        cleanup_files(in_path, out_path)
        raise
    except Exception as e:
        traceback.print_exc()
        cleanup_files(in_path, out_path)
        raise HTTPException(status_code=500, detail=f"Could not rotate the PDF ({type(e).__name__}). Please try again.")
