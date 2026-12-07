import os
import re
import uuid
import shutil
import zipfile
from typing import List

from fastapi import APIRouter, UploadFile, File, Form, HTTPException
from fastapi.responses import FileResponse
from pypdf import PdfReader, PdfWriter
from starlette.background import BackgroundTask

router = APIRouter()

WORK_DIR = "temp_uploads"
MAX_BYTES = 50 * 1024 * 1024   # 50 MB per file
MAX_OUTPUTS = 500              # safety cap on number of output files
os.makedirs(WORK_DIR, exist_ok=True)


def parse_ranges(text: str, total: int) -> List[List[int]]:
    """
    "1-3, 5, 8-"  ->  [[0,1,2], [4], [7,...,total-1]]
    Page numbers are 1-based in the text, 0-based in the result.
    """
    ranges: List[List[int]] = []
    for token in re.split(r"[,\s;]+", text.strip()):
        if not token:
            continue
        m = re.fullmatch(r"(\d+)(?:-(\d*))?", token)
        if not m:
            raise HTTPException(400, f"Invalid page range: '{token}'. Use e.g. 1-3, 5, 8-")
        start = int(m.group(1))
        if m.group(2) is None:        # single page: "5"
            end = start
        elif m.group(2) == "":        # open ended: "8-"
            end = total
        else:                         # "1-3"
            end = int(m.group(2))
        if start < 1 or end < start or end > total:
            raise HTTPException(
                400, f"Range '{token}' is outside the document (it has {total} pages)."
            )
        ranges.append(list(range(start - 1, end)))
    if not ranges:
        raise HTTPException(400, "Please enter at least one page or page range.")
    return ranges


def label(pages: List[int]) -> str:
    return f"{pages[0] + 1}" if len(pages) == 1 else f"{pages[0] + 1}-{pages[-1] + 1}"


def write_pdf(reader: PdfReader, pages: List[int], path: str) -> None:
    writer = PdfWriter()
    for i in pages:
        writer.add_page(reader.pages[i])
    with open(path, "wb") as f:
        writer.write(f)


@router.post("/split")
async def split_pdf(
    file: UploadFile = File(...),
    mode: str = Form("ranges"),     # "ranges" | "every" | "extract"
    ranges: str = Form(""),         # used by "ranges" and "extract"
    every: int = Form(1),           # used by "every"
):
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(400, "Only PDF files are supported.")
    if mode not in ("ranges", "every", "extract"):
        raise HTTPException(400, "Unknown split mode.")

    job_id = str(uuid.uuid4())
    job_dir = os.path.join(WORK_DIR, f"split_{job_id}")
    os.makedirs(job_dir)
    cleanup = BackgroundTask(shutil.rmtree, job_dir, ignore_errors=True)

    try:
        base = os.path.splitext(os.path.basename(file.filename))[0]
        base = re.sub(r'[\\/:*?"<>|]+', "_", base).strip() or "document"

        # ---- save upload (with size limit) ----
        src = os.path.join(job_dir, "input.pdf")
        size = 0
        with open(src, "wb") as buf:
            while chunk := await file.read(1024 * 1024):
                size += len(chunk)
                if size > MAX_BYTES:
                    raise HTTPException(400, "File is too large (max 50 MB).")
                buf.write(chunk)

        # ---- open PDF ----
        try:
            reader = PdfReader(src)
            if reader.is_encrypted and not reader.decrypt(""):
                raise HTTPException(400, "This PDF is password protected.")
            total = len(reader.pages)
        except HTTPException:
            raise
        except Exception:
            raise HTTPException(400, "Could not read this PDF. The file may be damaged.")

        # ---- decide which pages go in which output file ----
        if mode == "every":
            n = max(1, every)
            groups = [list(range(i, min(i + n, total))) for i in range(0, total, n)]
        elif mode == "extract":
            merged = [p for r in parse_ranges(ranges, total) for p in r]
            groups = [merged]
        else:  # "ranges"
            groups = parse_ranges(ranges, total)

        if len(groups) > MAX_OUTPUTS:
            raise HTTPException(400, f"Too many output files (max {MAX_OUTPUTS}).")

        # ---- write outputs ----
        outputs = []
        for pages in groups:
            name = f"{base}_pages_{label(pages)}.pdf" if mode != "extract" \
                else f"{base}_extracted.pdf"
            if mode == "every" and len(pages) == 1:
                name = f"{base}_page_{pages[0] + 1}.pdf"
            # avoid duplicate names (e.g. the same range typed twice)
            stem, k = name[:-4], 2
            while any(o[0] == name for o in outputs):
                name = f"{stem}_{k}.pdf"
                k += 1
            path = os.path.join(job_dir, f"out_{len(outputs)}.pdf")
            write_pdf(reader, pages, path)
            outputs.append((name, path))

        # ---- single file -> PDF, many files -> ZIP ----
        headers = {"X-Output-Count": str(len(outputs))}
        if len(outputs) == 1:
            return FileResponse(
                outputs[0][1],
                filename=outputs[0][0],
                media_type="application/pdf",
                headers=headers,
                background=cleanup,
            )

        zip_path = os.path.join(job_dir, "split.zip")
        with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
            for name, path in outputs:
                z.write(path, arcname=name)
        return FileResponse(
            zip_path,
            filename=f"{base}_split.zip",
            media_type="application/zip",
            headers=headers,
            background=cleanup,
        )

    except HTTPException:
        shutil.rmtree(job_dir, ignore_errors=True)
        raise
    except Exception as e:
        shutil.rmtree(job_dir, ignore_errors=True)
        raise HTTPException(500, f"Split failed: {e}")
