import os
import uuid
import secrets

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
MAX_PW = 40                      # PDF encryption in PyMuPDF accepts up to 40 characters

ALL_PERMS = 4095
# "Locked" keeps printing and screen readers working, but blocks copying and editing.
LOCKED_PERMS = fitz.PDF_PERM_PRINT | fitz.PDF_PERM_PRINT_HQ | fitz.PDF_PERM_ACCESSIBILITY


def cleanup_files(*paths: str):
    for p in paths:
        try:
            if os.path.exists(p):
                os.remove(p)
        except Exception:
            pass


@router.post("/protect-pdf")
def protect_pdf(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    password: str = Form(""),
    restrict: str = Form("no"),
):
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported.")
    if not password:
        raise HTTPException(status_code=400, detail="Please type a password.")
    if len(password) > MAX_PW:
        raise HTTPException(status_code=400, detail=f"Please use a password of {MAX_PW} characters or fewer.")

    job_id = str(uuid.uuid4())
    base = os.path.splitext(os.path.basename(file.filename))[0] or "document"
    in_path = os.path.join(UPLOAD_DIR, f"{job_id}_protect_in.pdf")
    out_path = os.path.join(OUTPUT_DIR, f"{job_id}_protected.pdf")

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
        if doc.needs_pass or doc.is_encrypted:
            doc.close()
            raise HTTPException(status_code=400, detail="This PDF already has a password. Unlock it first, then protect it again.")

        locked = restrict == "yes"
        doc.save(
            out_path,
            encryption=fitz.PDF_ENCRYPT_AES_256,
            user_pw=password,                       # needed to open the file
            owner_pw=secrets.token_urlsafe(24),     # random, so the open-password cannot lift the restrictions
            permissions=LOCKED_PERMS if locked else ALL_PERMS,
            garbage=3,
            deflate=True,
        )
        doc.close()

        background_tasks.add_task(cleanup_files, in_path, out_path)
        return FileResponse(
            path=out_path,
            filename=f"{base}_protected.pdf",
            media_type="application/pdf",
            headers={
                "X-Note": "Locked with AES-256. Copying and editing are blocked. Keep your password safe." if locked else "Locked with AES-256. Keep your password safe: it cannot be recovered.",
                "X-Output-Count": "1",
            },
        )
    except HTTPException:
        cleanup_files(in_path, out_path)
        raise
    except Exception:
        cleanup_files(in_path, out_path)
        raise HTTPException(status_code=500, detail="Could not protect the PDF. Please try again.")
