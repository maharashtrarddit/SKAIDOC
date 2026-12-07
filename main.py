import os
import uuid
import shutil
import tempfile
import zipfile
from typing import List

import fitz  # PyMuPDF
from fastapi import FastAPI, UploadFile, File, Form, HTTPException, BackgroundTasks
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from converter import process_pdf_to_word

app = FastAPI(title="SKAIDOC - AI PDF Tools")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

UPLOAD_DIR = "temp_uploads"
OUTPUT_DIR = "outputs"
MAX_FILES = 20
MAX_FILE_MB = 50

os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(OUTPUT_DIR, exist_ok=True)


def cleanup_files(*file_paths: str):
    for path in file_paths:
        if os.path.exists(path):
            try:
                os.remove(path)
            except Exception:
                pass


def merge_pdfs(pdf_paths, out_path, names=None):
    """Merge PDFs in the given order into out_path."""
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


def parse_page_ranges(range_str: str, total_pages: int) -> List[List[int]]:
    """Converts strings like '1-3, 5, 7-8' into 0-based page index lists."""
    groups = []
    parts = [p.strip() for p in range_str.split(",") if p.strip()]
    if not parts:
        raise ValueError("Enter valid page numbers or ranges (e.g., 1-3, 5).")

    for part in parts:
        if "-" in part:
            bounds = part.split("-")
            if len(bounds) != 2 or not bounds[0].isdigit() or not bounds[1].isdigit():
                raise ValueError(f"Invalid range format: '{part}'. Use format like 1-3.")
            start, end = int(bounds[0]), int(bounds[1])
            if start < 1 or end > total_pages or start > end:
                raise ValueError(f"Range '{part}' is out of bounds (document has {total_pages} pages).")
            groups.append(list(range(start - 1, end)))
        else:
            if not part.isdigit():
                raise ValueError(f"Invalid page number: '{part}'.")
            page = int(part)
            if page < 1 or page > total_pages:
                raise ValueError(f"Page {page} is out of bounds (document has {total_pages} pages).")
            groups.append([page - 1])
    return groups


@app.get("/")
def serve_home():
    return FileResponse("index.html")


@app.post("/convert")
async def convert_pdf(
    background_tasks: BackgroundTasks, file: UploadFile = File(...)
):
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


@app.post("/merge")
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

    background.add_task(shutil.rmtree, tmpdir, True)
    return FileResponse(out_path, media_type="application/pdf", filename="merged.pdf")


@app.post("/split")
def split_endpoint(
    background: BackgroundTasks,
    file: UploadFile = File(...),
    mode: str = Form("all"),
    ranges: str = Form("")
):
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported.")

    tmpdir = tempfile.mkdtemp(prefix="skaidoc_split_")
    input_path = os.path.join(tmpdir, "input.pdf")
    base_name = os.path.splitext(file.filename)[0]

    try:
        with open(input_path, "wb") as dst:
            shutil.copyfileobj(file.file, dst)

        if os.path.getsize(input_path) > MAX_FILE_MB * 1024 * 1024:
            raise ValueError(f"File is larger than {MAX_FILE_MB} MB.")

        src = fitz.open(input_path)
        if src.needs_pass:
            src.close()
            raise ValueError("PDF is password-protected. Remove the password first.")

        total_pages = len(src)
        if total_pages < 2:
            src.close()
            raise ValueError("PDF must have at least 2 pages to split.")

        if mode == "ranges":
            page_groups = parse_page_ranges(ranges, total_pages)
        else:
            page_groups = [[i] for i in range(total_pages)]

        output_files = []
        for pages in page_groups:
            out_doc = fitz.open()
            for p in pages:
                out_doc.insert_pdf(src, from_page=p, to_page=p)

            label = f"page_{pages[0]+1}" if len(pages) == 1 else f"pages_{pages[0]+1}-{pages[-1]+1}"
            part_filename = f"{base_name}_{label}.pdf"
            part_path = os.path.join(tmpdir, part_filename)
            out_doc.save(part_path, garbage=3, deflate=True)
            out_doc.close()
            output_files.append((part_path, part_filename))

        src.close()

        if len(output_files) == 1:
            final_path, final_name = output_files[0]
            media_type = "application/pdf"
        else:
            final_name = f"{base_name}_split.zip"
            final_path = os.path.join(tmpdir, final_name)
            with zipfile.ZipFile(final_path, "w", zipfile.ZIP_DEFLATED) as zf:
                for fpath, fname in output_files:
                    zf.write(fpath, arcname=fname)
            media_type = "application/zip"

    except ValueError as e:
        shutil.rmtree(tmpdir, ignore_errors=True)
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        shutil.rmtree(tmpdir, ignore_errors=True)
        raise HTTPException(status_code=500, detail=f"Split failed: {e}")

    background.add_task(shutil.rmtree, tmpdir, True)
    return FileResponse(final_path, media_type=media_type, filename=final_name)
