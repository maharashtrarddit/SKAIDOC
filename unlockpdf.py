import os
import re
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

# Every permission the PDF format can switch off. If all are present, nothing is restricted.
FULL = (fitz.PDF_PERM_PRINT | fitz.PDF_PERM_MODIFY | fitz.PDF_PERM_COPY | fitz.PDF_PERM_ANNOTATE
        | fitz.PDF_PERM_FORM | fitz.PDF_PERM_ACCESSIBILITY | fitz.PDF_PERM_ASSEMBLE | fitz.PDF_PERM_PRINT_HQ)


def cleanup_files(*paths: str):
    for p in paths:
        try:
            if os.path.exists(p):
                os.remove(p)
        except Exception:
            pass


@router.post("/unlock-pdf")
def unlock_pdf(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    password: str = Form(""),
):
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported.")

    job_id = str(uuid.uuid4())
    base = os.path.splitext(os.path.basename(file.filename))[0] or "document"
    base = re.sub(r"_protected$", "", base) or "document"
    in_path = os.path.join(UPLOAD_DIR, f"{job_id}_unlock_in.pdf")
    out_path = os.path.join(OUTPUT_DIR, f"{job_id}_unlocked.pdf")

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

        if not doc.needs_pass:
            doc.close()
            raise HTTPException(status_code=400, detail="This PDF does not ask for a password, so there is nothing to unlock.")
        if not password:
            doc.close()
            raise HTTPException(status_code=400, detail="Please type the password of this PDF.")

        level = doc.authenticate(password)          # 0 = wrong, 2 = open-password, 4 = owner password, 6 = both
        if not level:
            doc.close()
            raise HTTPException(status_code=400, detail="That password is not correct. Please check it and try again.")

        kept = False
        if level == 2 and (doc.permissions & FULL) != FULL:
            # The open-password was given, but not the owner password: remove the password to open,
            # and keep the owner's printing / copying / editing limits as they were.
            doc.save(out_path, encryption=fitz.PDF_ENCRYPT_AES_256, user_pw="", owner_pw=secrets.token_urlsafe(24),
                     permissions=doc.permissions, garbage=3, deflate=True)
            kept = True
        else:
            doc.save(out_path, encryption=fitz.PDF_ENCRYPT_NONE, garbage=3, deflate=True)
        doc.close()

        background_tasks.add_task(cleanup_files, in_path, out_path)
        return FileResponse(
            path=out_path,
            filename=f"{base}_unlocked.pdf",
            media_type="application/pdf",
            headers={
                "X-Note": "The password was removed. The limits set by the owner (copying, editing) were kept." if kept else "The password was removed.",
                "X-Output-Count": "1",
            },
        )
    except HTTPException:
        cleanup_files(in_path, out_path)
        raise
    except Exception as e:
        import traceback
        traceback.print_exc()
        cleanup_files(in_path, out_path)
        raise HTTPException(status_code=500, detail=f"Could not unlock the PDF ({type(e).__name__}). Please try again.")
