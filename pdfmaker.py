"""pdfmaker.py - POST /to-pdf : PowerPoint / Excel / Word / image  ->  PDF"""
import os
import uuid
import threading

from fastapi import APIRouter, UploadFile, File, HTTPException, BackgroundTasks
from fastapi.responses import FileResponse

from office2pdf import convert_to_pdf, OFFICE_EXTS, IMAGE_EXTS

router = APIRouter()

UPLOAD_DIR = "temp_uploads"
OUTPUT_DIR = "outputs"
os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(OUTPUT_DIR, exist_ok=True)

ALLOWED = OFFICE_EXTS | IMAGE_EXTS
MAX_BYTES = int(os.getenv("TOPDF_MAX_MB", "50")) * 1024 * 1024
# LibreOffice is memory-heavy: only run a few conversions at once.
_slots = threading.BoundedSemaphore(int(os.getenv("TOPDF_MAX_JOBS", "2")))


def _cleanup(*paths: str):
    for p in paths:
        try:
            if os.path.exists(p):
                os.remove(p)
        except Exception:
            pass


@router.post("/to-pdf")
def to_pdf_endpoint(background_tasks: BackgroundTasks, file: UploadFile = File(...)):
    # plain "def": conversion is slow and blocking, so FastAPI runs it in a thread
    name = file.filename or ""
    base, ext = os.path.splitext(name)
    ext = ext.lower()
    if ext not in ALLOWED:
        raise HTTPException(
            status_code=400,
            detail="Unsupported file. Use PowerPoint, Excel, Word or an image (JPG, PNG, ...).",
        )

    job_id = str(uuid.uuid4())
    src = os.path.join(UPLOAD_DIR, f"{job_id}{ext}")
    dst = os.path.join(OUTPUT_DIR, f"{job_id}.pdf")

    try:
        size = 0
        with open(src, "wb") as buf:
            while True:
                chunk = file.file.read(1024 * 1024)
                if not chunk:
                    break
                size += len(chunk)
                if size > MAX_BYTES:
                    raise HTTPException(
                        status_code=413,
                        detail=f"File too large (limit {MAX_BYTES // 1048576} MB).",
                    )
                buf.write(chunk)

        with _slots:
            convert_to_pdf(src, dst)

        background_tasks.add_task(_cleanup, src, dst)
        return FileResponse(
            path=dst,
            filename=f"{base or 'document'}.pdf",
            media_type="application/pdf",
        )
    except HTTPException:
        _cleanup(src, dst)
        raise
    except Exception as e:
        _cleanup(src, dst)
        raise HTTPException(status_code=500, detail=f"Conversion failed: {e}")
