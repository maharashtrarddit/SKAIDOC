import os
import json
import uuid
import shutil
import fitz  # PyMuPDF
from fastapi import APIRouter, UploadFile, File, Form, HTTPException, BackgroundTasks
from fastapi.responses import FileResponse

router = APIRouter()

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

@router.post("/pdf-forms")
def create_pdf_form(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    fields_json: str = Form(...)  # Expects JSON string of fields from frontend
):
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported.")

    try:
        fields = json.loads(fields_json)
    except json.JSONDecodeError:
        raise HTTPException(status_code=400, detail="Invalid JSON format for form fields.")

    job_id = str(uuid.uuid4())
    safe_base_name = os.path.splitext(file.filename)[0]
    input_pdf_path = os.path.join(UPLOAD_DIR, f"{job_id}_in.pdf")
    output_pdf_path = os.path.join(OUTPUT_DIR, f"{job_id}_form.pdf")

    try:
        with open(input_pdf_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        doc = fitz.open(input_pdf_path)

        for item in fields:
            page_num = item.get("page", 1) - 1  # Convert 1-based to 0-based index
            if page_num < 0 or page_num >= len(doc):
                continue

            page = doc[page_num]
            rect = fitz.Rect(item["x0"], item["y0"], item["x1"], item["y1"])
            field_type = item.get("type", "text")
            field_name = item.get("name", f"field_{uuid.uuid4().hex[:6]}")

            widget = fitz.Widget()
            widget.rect = rect
            widget.field_name = field_name
            widget.border_color = (0.2, 0.2, 0.2)
            widget.border_width = 1
            widget.fill_color = (0.95, 0.97, 1.0)  # Light blue tint for fillable boxes

            if field_type == "text":
                widget.field_type = fitz.PDF_WIDGET_TYPE_TEXT
                widget.text_fontsize = item.get("fontsize", 11)
                widget.field_value = item.get("default_value", "")
            elif field_type == "checkbox":
                widget.field_type = fitz.PDF_WIDGET_TYPE_CHECKBOX
                widget.field_value = item.get("checked", False)
            elif field_type == "dropdown":
                widget.field_type = fitz.PDF_WIDGET_TYPE_COMBOBOX
                widget.choice_values = item.get("options", ["Option 1", "Option 2"])
                widget.field_value = widget.choice_values[0]

            page.add_widget(widget)

        doc.save(output_pdf_path)
        doc.close()

        background_tasks.add_task(cleanup_files, input_pdf_path, output_pdf_path)

        return FileResponse(
            path=output_pdf_path,
            filename=f"{safe_base_name}_fillable.pdf",
            media_type="application/pdf",
        )

    except Exception as e:
        cleanup_files(input_pdf_path, output_pdf_path)
        raise HTTPException(status_code=500, detail=f"Failed to create PDF form: {str(e)}")
