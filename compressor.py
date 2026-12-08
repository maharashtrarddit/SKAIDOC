import os
import re
import shutil
import tempfile

import fitz  # PyMuPDF (rewrite_images needs PyMuPDF 1.24.2 or newer)
from fastapi import APIRouter, BackgroundTasks, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse

router = APIRouter()

MAX_FILE_MB = 50

# level -> (dpi_threshold, dpi_target, jpeg_quality); None = lossless only
LEVELS = {
    "low": None,                   # structure/stream cleanup only, no quality loss
    "recommended": (170, 130, 75),  # good balance for most documents
    "extreme": (110, 80, 45),       # smallest file, visibly lower image quality
}


def compress_pdf(src_path: str, out_path: str, level: str = "recommended"):
    """Compress a PDF. Raises ValueError with a clear message."""
    if level not in LEVELS:
        raise ValueError("Unknown compression level.")
    try:
        doc = fitz.open(src_path)
    except Exception:
        raise ValueError("Could not read this PDF. The file may be damaged.")
    try:
        if doc.needs_pass:
            raise ValueError("This PDF is password protected. Remove the password first.")

        settings = LEVELS[level]
        if settings and hasattr(doc, "rewrite_images"):
            threshold, target, quality = settings
            try:
                doc.rewrite_images(dpi_threshold=threshold, dpi_target=target, quality=quality)
            except Exception as e:  # some odd image types can fail; still do lossless cleanup
                print(f"rewrite_images skipped: {e}")

        doc.save(
            out_path,
            garbage=4,
            clean=True,
            deflate=True,
            deflate_images=True,
            deflate_fonts=True,
        )
    finally:
        doc.close()


@router.post("/compress")
def compress_endpoint(
    background: BackgroundTasks,
    file: UploadFile = File(...),
    level: str = Form("recommended"),
):
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported.")
    if level not in LEVELS:
        raise HTTPException(status_code=400, detail="Unknown compression level.")

    tmpdir = tempfile.mkdtemp(prefix="skaidoc_compress_")
    try:
        base = os.path.splitext(os.path.basename(file.filename))[0]
        base = re.sub(r'[\\/:*?"<>|]+', "_", base).strip() or "document"

        src = os.path.join(tmpdir, "input.pdf")
        with open(src, "wb") as dst:
            shutil.copyfileobj(file.file, dst)
        original = os.path.getsize(src)
        if original > MAX_FILE_MB * 1024 * 1024:
            raise ValueError(f"File is too large (max {MAX_FILE_MB} MB).")

        out = os.path.join(tmpdir, "output.pdf")
        compress_pdf(src, out, level)
        compressed = os.path.getsize(out)

        # never hand back a bigger file than the one uploaded
        already_small = compressed >= original
        send_path = src if already_small else out
        final_size = original if already_small else compressed
    except ValueError as e:
        shutil.rmtree(tmpdir, ignore_errors=True)
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        shutil.rmtree(tmpdir, ignore_errors=True)
        raise HTTPException(status_code=500, detail=f"Compression failed: {e}")

    background.add_task(shutil.rmtree, tmpdir, True)
    return FileResponse(
        send_path,
        media_type="application/pdf",
        filename=f"{base}_compressed.pdf",
        headers={
            "X-Original-Size": str(original),
            "X-Compressed-Size": str(final_size),
        },
    )
