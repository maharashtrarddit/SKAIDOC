import os
import re
import uuid
import shutil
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


def cleanup_files(*paths: str):
    for p in paths:
        try:
            if os.path.exists(p):
                os.remove(p)
        except Exception:
            pass


def parse_pages(spec: str, total: int) -> set:
    """'1, 3, 5-7, last' -> {1, 3, 5, 6, 7, total} (1-based). Raises ValueError with a friendly message."""
    spec = (spec or "").strip().lower()
    if not spec:
        raise ValueError("Type the pages you want to remove, for example 2, 5-7.")

    def num(tok: str) -> int:
        if tok in ("last", "end"):
            return total
        if tok.isdigit():
            return int(tok)
        raise ValueError(f"“{tok}” is not a page number. Use numbers like 2, 5-7.")

    pages = set()
    for part in re.split(r"[,;\s]+", spec):
        if not part:
            continue
        if "-" in part:
            a, _, b = part.partition("-")
            start, end = num(a), num(b)
            if start > end:
                raise ValueError(f"The range {part} is backwards. Write it as {end}-{start}.")
        else:
            start = end = num(part)
        if start < 1 or end > total:
            raise ValueError(f"This PDF has {total} page{'s' if total != 1 else ''}. Please choose pages between 1 and {total}.")
        pages.update(range(start, end + 1))
    return pages


@router.post("/remove-pages")
def remove_pages(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    pages: str = Form(""),
):
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported.")

    job_id = str(uuid.uuid4())
    base = os.path.splitext(os.path.basename(file.filename))[0] or "document"
    in_path = os.path.join(UPLOAD_DIR, f"{job_id}.pdf")
    out_path = os.path.join(OUTPUT_DIR, f"{job_id}_removed.pdf")

    try:
        with open(in_path, "wb") as buf:
            shutil.copyfileobj(file.file, buf)
        if os.path.getsize(in_path) > MAX_BYTES:
            raise HTTPException(status_code=413, detail="This file is larger than 50 MB.")

        try:
            doc = fitz.open(in_path)
        except Exception:
            raise HTTPException(status_code=400, detail="This file could not be read as a PDF.")

        try:
            if doc.needs_pass:
                raise HTTPException(status_code=400, detail="This PDF is password protected. Unlock it first.")
            total = doc.page_count
            try:
                remove = parse_pages(pages, total)
            except ValueError as e:
                raise HTTPException(status_code=400, detail=str(e))
            keep = [i for i in range(total) if (i + 1) not in remove]
            if not keep:
                raise HTTPException(status_code=400, detail="You can’t remove every page. Leave at least one page.")
            doc.select(keep)
            doc.save(out_path, garbage=3, deflate=True)
        finally:
            doc.close()

        background_tasks.add_task(cleanup_files, in_path, out_path)
        note = f"Removed {len(remove)} page{'s' if len(remove) != 1 else ''}. {len(keep)} page{'s' if len(keep) != 1 else ''} left."
        return FileResponse(
            path=out_path,
            filename=f"{base}_removed.pdf",
            media_type="application/pdf",
            headers={"X-Note": note, "X-Output-Count": "1"},
        )
    except HTTPException:
        cleanup_files(in_path, out_path)
        raise
    except Exception as e:
        cleanup_files(in_path, out_path)
        raise HTTPException(status_code=500, detail=f"Could not remove pages: {e}")
