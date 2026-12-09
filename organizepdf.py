import os
import json
import uuid
from typing import List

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

MAX_EACH = 50 * 1024 * 1024
MAX_TOTAL = 120 * 1024 * 1024
MAX_FILES = 20
MAX_PAGES = 500


def cleanup_files(*paths: str):
    for p in paths:
        try:
            if os.path.exists(p):
                os.remove(p)
        except Exception:
            pass


def parse_plan(raw: str, totals: List[int]):
    """'[[0,2,0],[1,0,90]]' -> [(file, page, turn), ...] in the new order.
    file = which uploaded PDF (0-based), page = its page (0-based), turn = extra clockwise degrees."""
    try:
        data = json.loads(raw or "[]")
        plan = [(int(f), int(p), int(r) % 360) for f, p, r in data]
    except Exception:
        raise HTTPException(status_code=400, detail="The page list could not be read. Please reload the page and try again.")
    if not plan:
        raise HTTPException(status_code=400, detail="There are no pages left. Keep at least one page.")
    if len(plan) > MAX_PAGES:
        raise HTTPException(status_code=400, detail=f"Please keep {MAX_PAGES} pages or fewer.")
    seen = set()
    for f, p, r in plan:
        if f < 0 or f >= len(totals):
            raise HTTPException(status_code=400, detail="The page list does not match the files. Please reload the page and try again.")
        if p < 0 or p >= totals[f]:
            raise HTTPException(status_code=400, detail=f"Page {p + 1} does not exist in file {f + 1}.")
        if r % 90 != 0:
            raise HTTPException(status_code=400, detail="Pages can only be turned in steps of 90 degrees.")
        if (f, p) in seen:
            raise HTTPException(status_code=400, detail="A page was listed twice. Please reload the page and try again.")
        seen.add((f, p))
    return plan


@router.post("/organize-pdf")
def organize_pdf(
    background_tasks: BackgroundTasks,
    files: List[UploadFile] = File(...),
    plan: str = Form("[]"),
):
    if not files:
        raise HTTPException(status_code=400, detail="Please add a PDF file.")
    if len(files) > MAX_FILES:
        raise HTTPException(status_code=400, detail=f"Please use {MAX_FILES} files or fewer.")
    for up in files:
        if not up.filename or not up.filename.lower().endswith(".pdf"):
            raise HTTPException(status_code=400, detail="Only PDF files are supported.")

    job_id = str(uuid.uuid4())
    base = os.path.splitext(os.path.basename(files[0].filename))[0] or "document"
    in_paths = [os.path.join(UPLOAD_DIR, f"{job_id}_organize_{n}.pdf") for n in range(len(files))]
    out_path = os.path.join(OUTPUT_DIR, f"{job_id}_organized.pdf")
    docs = []

    try:
        total_bytes = 0
        for n, up in enumerate(files):
            size = 0
            with open(in_paths[n], "wb") as buf:
                while True:
                    chunk = up.file.read(1024 * 1024)
                    if not chunk:
                        break
                    size += len(chunk)
                    total_bytes += len(chunk)
                    if size > MAX_EACH:
                        raise HTTPException(status_code=413, detail=f"{up.filename} is larger than 50 MB.")
                    if total_bytes > MAX_TOTAL:
                        raise HTTPException(status_code=413, detail="The files are too large together (120 MB limit).")
                    buf.write(chunk)
            try:
                d = fitz.open(in_paths[n])
            except Exception:
                raise HTTPException(status_code=400, detail=f"{up.filename} could not be opened. It may be damaged.")
            docs.append(d)
            if d.needs_pass:
                raise HTTPException(status_code=400, detail=f"{up.filename} is password protected. Unlock it first, then try again.")

        steps = parse_plan(plan, [d.page_count for d in docs])

        if len({f for f, _, _ in steps}) == 1:
            # One file: keep its pages in the new order (keeps bookmarks, forms and file size tidy).
            out = docs[steps[0][0]]
            out.select([p for _, p, _ in steps])
        else:
            # Several files: copy runs of neighbouring pages together, so shared fonts are copied once.
            out = fitz.open()
            i = 0
            while i < len(steps):
                f, p, _ = steps[i]
                j = i
                while j + 1 < len(steps) and steps[j + 1][0] == f and steps[j + 1][1] == steps[j][1] + 1:
                    j += 1
                out.insert_pdf(docs[f], from_page=p, to_page=steps[j][1])
                i = j + 1
        for pos, (_, _, turn) in enumerate(steps):
            if turn:
                page = out[pos]
                page.set_rotation((page.rotation + turn) % 360)
        out.save(out_path, deflate=True, garbage=4)
        count = out.page_count
        if out is not docs[0] and all(out is not d for d in docs):
            out.close()
        for d in docs:
            try:
                d.close()
            except Exception:
                pass
        docs = []

        for p in in_paths:
            cleanup_files(p)
        background_tasks.add_task(cleanup_files, out_path)
        return FileResponse(
            path=out_path,
            filename=f"{base}_organized.pdf",
            media_type="application/pdf",
            headers={"X-Note": f"{count} page{'s' if count != 1 else ''} in the new PDF.", "X-Output-Count": "1"},
        )
    except HTTPException:
        for d in docs:
            try:
                d.close()
            except Exception:
                pass
        cleanup_files(out_path, *in_paths)
        raise
    except Exception:
        for d in docs:
            try:
                d.close()
            except Exception:
                pass
        cleanup_files(out_path, *in_paths)
        raise HTTPException(status_code=500, detail="Could not organize the PDF. Please try again.")
