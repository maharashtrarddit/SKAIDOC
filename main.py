import os
import uuid
import shutil
from fastapi import FastAPI, UploadFile, File, HTTPException, BackgroundTasks
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from converter import process_pdf_to_word

app = FastAPI(title="AI PDF to Word Converter")

# Allow frontend requests from any origin
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

UPLOAD_DIR = "temp_uploads"
OUTPUT_DIR = "outputs"
os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(OUTPUT_DIR, exist_ok=True)


def cleanup_files(*file_paths: str):
    """Deletes temporary PDF and DOCX files after download completes."""
    for path in file_paths:
        if os.path.exists(path):
            try:
                os.remove(path)
            except Exception:
                pass


@app.get("/")
def health_check():
    return {
        "status": "online",
        "message": "AI PDF to Word API is running. Send a POST request to /convert",
    }


@app.post("/convert")
async def convert_pdf(
    background_tasks: BackgroundTasks, file: UploadFile = File(...)
):
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=400, detail="Only PDF files are supported."
        )

    # Generate unique file paths to prevent collisions between concurrent users
    job_id = str(uuid.uuid4())
    safe_base_name = os.path.splitext(file.filename)[0]
    input_pdf_path = os.path.join(UPLOAD_DIR, f"{job_id}.pdf")
    output_docx_path = os.path.join(OUTPUT_DIR, f"{job_id}.docx")

    try:
        # Save uploaded PDF to disk
        with open(input_pdf_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        # Convert PDF to Word
        mode_used = process_pdf_to_word(input_pdf_path, output_docx_path)

        # Schedule automatic file deletion right after the response finishes sending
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
