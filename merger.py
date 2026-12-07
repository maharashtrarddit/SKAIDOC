import os
import shutil
import tempfile
from typing import List

import fitz  # PyMuPDF (already used by converter.py)
from fastapi import APIRouter, BackgroundTasks, File, HTTPException, UploadFile
from fastapi.responses import FileResponse

router = APIRouter()

MAX_FILES = 20
MAX_FILE_MB = 50


def merge_pdfs(pdf_paths, out_path, names=None):
    """Merge PDFs in the given order into out_path. Raises ValueError with a clear message."""
    names = names or [os.path.basename(p) for p in pdf_paths]
    out = fitz.open()
    try:
        for path, name in zip(pdf_paths, names):
            try:
                src = fitz.open(path)
            except Exception:
                raise ValueError(f"'{name}' is not a valid PDF file.")
            try:
                if src.needs_pass:
                    raise ValueError(f"'{name}' is password-protected. Remove the password first.")
                out.insert_pdf(src)
            finally:
                src.close()
        out.save(out_path, garbage=3, deflate=True)
    finally:
        out.close()


@router.post("/merge")
def merge_endpoint(background: BackgroundTasks, files: List[UploadFile] = File(...)):
    if len(files) < 2:
        raise HTTPException(status_code=400, detail="Select at least 2 PDF files to merge.")
    if len(files) > MAX_FILES:
        raise HTTPException(status_code=400, detail=f"You can merge up to {MAX_FILES} files at a time.")

    tmpdir = tempfile.mkdtemp(prefix="skaidoc_merge_")
    try:
        paths, names = [], []
        for i, f in enumerate(files):
            path = os.path.join(tmpdir, f"in_{i}.pdf")
            with open(path, "wb") as dst:
                shutil.copyfileobj(f.file, dst)
            if os.path.getsize(path) > MAX_FILE_MB * 1024 * 1024:
                raise ValueError(f"'{f.filename}' is larger than {MAX_FILE_MB} MB.")
            paths.append(path)
            names.append(f.filename or f"file {i + 1}")

        out_path = os.path.join(tmpdir, "merged.pdf")
        merge_pdfs(paths, out_path, names)
    except ValueError as e:
        shutil.rmtree(tmpdir, ignore_errors=True)
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        shutil.rmtree(tmpdir, ignore_errors=True)
        raise HTTPException(status_code=500, detail=f"Merge failed: {e}")

    # delete temp files after the response is sent
    background.add_task(shutil.rmtree, tmpdir, True)
    return FileResponse(out_path, media_type="application/pdf", filename="merged.pdf")
