import os
import uuid
import shutil
from fastapi import FastAPI, UploadFile, File, HTTPException, BackgroundTasks
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from converter import process_pdf_to_word
from split import router as split_router
from merger import router as merge_router
from compressor import router as compress_router
from exporter import router as export_router
from pdfmaker import router as pdfmaker_router
from signpdf import router as sign_router
from audiodoc import router as audio_router
from removepages import router as removepages_router
from scantopdf import router as scantopdf_router
from extractpages import router as extractpages_router
from protectpdf import router as protectpdf_router
from unlockpdf import router as unlockpdf_router
from pagenum import router as pagenum_router
from rotatepdf import router as rotatepdf_router
from croppdf import router as croppdf_router
from repairpdf import router as repairpdf_router
from ocrpdf import router as ocrpdf_router
from watermark import router as watermark_router
from organizepdf import router as organizepdf_router
from formpdf import router as formpdf_router
from auth import router as auth_router

app = FastAPI(title="SKAIDOC - AI PDF to Word Converter")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["X-Output-Count", "X-Conversion-Mode", "X-Original-Size", "X-Compressed-Size", "X-Note", "Content-Disposition"],
)

app.include_router(split_router)
app.include_router(merge_router)
app.include_router(compress_router)
app.include_router(export_router)
app.include_router(pdfmaker_router)
app.include_router(sign_router)
app.include_router(audio_router)
app.include_router(removepages_router)
app.include_router(scantopdf_router)
app.include_router(extractpages_router)
app.include_router(protectpdf_router)
app.include_router(unlockpdf_router)
app.include_router(pagenum_router)
app.include_router(rotatepdf_router)
app.include_router(croppdf_router)
app.include_router(repairpdf_router)
app.include_router(ocrpdf_router)
app.include_router(watermark_router)
app.include_router(organizepdf_router)
app.include_router(formpdf_router)
app.include_router(auth_router)

UPLOAD_DIR = "temp_uploads"
OUTPUT_DIR = "outputs"
os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(OUTPUT_DIR, exist_ok=True)

def cleanup_files(*file_paths: str):
    for path in file_paths:
        if os.path.exists(path):
            try:
                os.remove(path)
            except Exception:
                pass

@app.get("/")
def serve_home():
    return FileResponse("index.html")

@app.get("/logo.jpg")
def serve_logo():
    if not os.path.exists("logo.jpg"):
        raise HTTPException(status_code=404, detail="logo.jpg not found")
    return FileResponse("logo.jpg", media_type="image/jpeg")

@app.get("/logo.png")
def serve_logo_png():
    if not os.path.exists("logo.png"):
        raise HTTPException(status_code=404, detail="logo.png not found")
    return FileResponse("logo.png", media_type="image/png")

@app.get("/favicon.png")
def serve_favicon():
    if not os.path.exists("favicon.png"):
        raise HTTPException(status_code=404, detail="favicon.png not found")
    return FileResponse("favicon.png", media_type="image/png")

@app.post("/convert")
def convert_pdf(
    background_tasks: BackgroundTasks, file: UploadFile = File(...)
):  # plain "def" on purpose: the conversion is slow and blocking, so it must run in a thread
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=400, detail="Only PDF files are supported."
        )

    job_id = str(uuid.uuid4())
    safe_base_name = os.path.splitext(file.filename)[0]
    input_pdf_path = os.path.join(UPLOAD_DIR, f"{job_id}.pdf")
    output_docx_path = os.path.join(OUTPUT_DIR, f"{job_id}.docx")

    try:
        with open(input_pdf_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        mode_used = process_pdf_to_word(input_pdf_path, output_docx_path)

        background_tasks.add_task(
            cleanup_files, input_pdf_path, output_docx_path
        )

        return FileResponse(
            path=output_docx_path,
            filename=f"{safe_base_name}.docx",
            media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            headers={"X-Conversion-Mode": mode_used},
        )

    except Exception as e:
        cleanup_files(input_pdf_path, output_docx_path)
        raise HTTPException(
            status_code=500, detail=f"Conversion failed: {str(e)}"
        )
