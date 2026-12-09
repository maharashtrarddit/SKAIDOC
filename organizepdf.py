import os
import json
import uuid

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
MAX_PAGES = 500


def cleanup_files(*paths: str):
    for p in paths:
        try:
            if os.path.exists(p):
                os.remove(p)
        except Exception:
            pass


def parse_plan(raw: str, total: int):
    """'[[2,0],[0,90]]' -> [(2, 0), (0, 90)]: source page (0-based) and extra clockwise turn, in the new order."""
    try:
        data = json.loads(raw or "[]")
        plan = [(int(i), int(r) % 360) for i, r in data]
    except Exception:
        raise HTTPException(status_code=400, detail="The page list could not be read. Please reload the page and try again.")
    if not plan:
        raise HTTPException(status_code=400, detail="There are no pages left. Keep at least one page.")
    if len(plan) > MAX_PAGES:
        raise HTTPException(status_code=400, detail=f"Please keep {MAX_PAGES} pages or fewer.")
    seen = set()
    for i, r in plan:
        if i < 0 or i >= total:
            raise HTTPException(status_code=400, detail=f"Page {i + 1} does not exist. This PDF has {total} page{'s' if total != 1 else ''}.")
        if r % 90 != 0:
            raise HTTPException(status_code=400, detail="Pages can only be turned in steps of 90 degrees.")
        if i in seen:
            raise HTTPException(status_code=400, detail="A page was listed twice. Please reload the page and try again.")
        seen.add(i)
    return plan


@router.post("/organize-pdf")
def organize_pdf(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    plan: str = Form("[]"),
):
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported.")

    job_id = str(uuid.uuid4())
    base = os.path.splitext(os.path.basename(file.filename))[0] or "document"
    in_path = os.path.join(UPLOAD_DIR, f"{job_id}_organize_in.pdf")
    out_path = os.path.join(OUTPUT_DIR, f"{job_id}_organized.pdf")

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

        total = doc.page_count
        steps = parse_plan(plan, total)

        doc.select([i for i, _ in steps])                    # keep these pages, in this order
        for pos, (_, turn) in enumerate(steps):
            if turn:
                page = doc[pos]
                page.set_rotation((page.rotation + turn) % 360)
        doc.save(out_path, deflate=True, garbage=3)
        count = doc.page_count
        doc.close()

        background_tasks.add_task(cleanup_files, in_path, out_path)
        return FileResponse(
            path=out_path,
            filename=f"{base}_organized.pdf",
            media_type="application/pdf",
            headers={"X-Note": f"{count} of {total} pages in the new PDF.", "X-Output-Count": "1"},
        )
    except HTTPException:
        cleanup_files(in_path, out_path)
        raise
    except Exception:
        cleanup_files(in_path, out_path)
        raise HTTPException(status_code=500, detail="Could not organize the PDF. Please try again.")
