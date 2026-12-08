"""signpdf.py - POST /sign-pdf : digitally sign a PDF with a .pfx / .p12 certificate (DSC file).

The certificate and password are used only for this request and are deleted afterwards.
"""
import os
import uuid

from fastapi import APIRouter, UploadFile, File, Form, HTTPException, BackgroundTasks
from fastapi.responses import FileResponse
from pypdf import PdfReader

from pyhanko.sign import signers, fields
from pyhanko.sign.fields import SigFieldSpec
from pyhanko.pdf_utils.incremental_writer import IncrementalPdfFileWriter
from pyhanko.stamp import TextStampStyle

router = APIRouter()

UPLOAD_DIR = "temp_uploads"
OUTPUT_DIR = "outputs"
os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(OUTPUT_DIR, exist_ok=True)

MAX_PDF = 50 * 1024 * 1024
MAX_CERT = 1024 * 1024


def _cleanup(*paths):
    for p in paths:
        try:
            if p and os.path.exists(p):
                os.remove(p)
        except Exception:
            pass


def _save(upload: UploadFile, path: str, limit: int, what: str):
    size = 0
    with open(path, "wb") as buf:
        while True:
            chunk = upload.file.read(1024 * 1024)
            if not chunk:
                break
            size += len(chunk)
            if size > limit:
                raise HTTPException(413, f"{what} is too large.")
            buf.write(chunk)


@router.post("/sign-pdf")
def sign_pdf(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    cert: UploadFile = File(...),
    password: str = Form(""),
    reason: str = Form(""),
    page: int = Form(1),
    fx: float = Form(0.55),   # box position / size as fractions of the page,
    fy: float = Form(0.85),   # measured from the top-left corner
    fw: float = Form(0.35),
    fh: float = Form(0.08),
):
    if not (file.filename or "").lower().endswith(".pdf"):
        raise HTTPException(400, "Please choose a PDF file.")
    if not (cert.filename or "").lower().endswith((".pfx", ".p12")):
        raise HTTPException(400, "Certificate must be a .pfx or .p12 file.")

    job = str(uuid.uuid4())
    src = os.path.join(UPLOAD_DIR, f"{job}.pdf")
    pfx = os.path.join(UPLOAD_DIR, f"{job}.pfx")
    dst = os.path.join(OUTPUT_DIR, f"{job}.pdf")
    base = os.path.splitext(file.filename)[0] or "document"

    try:
        _save(file, src, MAX_PDF, "The PDF")
        _save(cert, pfx, MAX_CERT, "The certificate")

        try:
            signer = signers.SimpleSigner.load_pkcs12(pfx, passphrase=password.encode("utf-8"))
        except Exception:
            signer = None
        if signer is None:
            raise HTTPException(400, "Could not open the certificate. Check the file and password.")

        try:
            reader = PdfReader(src)
            n_pages = len(reader.pages)
            pg = min(max(page, 1), n_pages)
            box = reader.pages[pg - 1].mediabox
            W, H = float(box.width), float(box.height)
            left, bottom = float(box.left), float(box.bottom)
        except Exception:
            raise HTTPException(400, "This PDF could not be read (it may be damaged or password protected).")

        clamp = lambda v, lo, hi: max(lo, min(hi, v))
        fw, fh = clamp(fw, 0.05, 1.0), clamp(fh, 0.03, 1.0)
        fx, fy = clamp(fx, 0.0, 1.0 - fw), clamp(fy, 0.0, 1.0 - fh)
        x1, x2 = left + fx * W, left + (fx + fw) * W
        y2, y1 = bottom + H - fy * H, bottom + H - (fy + fh) * H   # PDF origin is bottom-left

        with open(src, "rb") as inf:
            w = IncrementalPdfFileWriter(inf)
            fields.append_signature_field(
                w, SigFieldSpec(sig_field_name="Signature1", on_page=pg - 1, box=(x1, y1, x2, y2))
            )
            meta = signers.PdfSignatureMetadata(
                field_name="Signature1", reason=reason.strip() or None
            )
            style = TextStampStyle(
                stamp_text="Digitally signed by: %(signer)s\nDate: %(ts)s", border_width=1
            )
            pdf_signer = signers.PdfSigner(meta, signer=signer, stamp_style=style)
            with open(dst, "wb") as out:
                pdf_signer.sign_pdf(w, output=out)

        _cleanup(src, pfx)
        background_tasks.add_task(_cleanup, dst)
        return FileResponse(dst, filename=f"{base}-signed.pdf", media_type="application/pdf")
    except HTTPException:
        _cleanup(src, pfx, dst)
        raise
    except Exception as e:
        _cleanup(src, pfx, dst)
        raise HTTPException(500, f"Signing failed: {e}")
