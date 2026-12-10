import os
import re
import uuid
import traceback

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
MIN_KEEP = 0.05                  # at least 5% of the width and height must stay


def cleanup_files(*paths: str):
    for p in paths:
        try:
            if os.path.exists(p):
                os.remove(p)
        except Exception:
            pass


def _num(token: str, total: int) -> int:
    t = token.strip().lower()
    if t in ("last", "end"):
        return total
    if t in ("first", "start"):
        return 1
    if not t.isdigit():
        raise HTTPException(status_code=400, detail=f"\u201c{token.strip()}\u201d is not a page number. Use numbers like 2-5, 1, 3, 7 or the words odd and even.")
    return int(t)


def parse_pages(spec: str, total: int):
    """'' / 'all' -> every page; 'odd' / 'even'; '1, 3, 5-7, last' -> those pages. Returns sorted zero-based indexes."""
    spec = (spec or "").replace("\u2013", "-").replace("\u2014", "-").replace(";", ",").strip()
    low = spec.lower()
    if not spec or low == "all":
        return list(range(total))
    if low == "odd":
        return list(range(0, total, 2))
    if low == "even":
        return list(range(1, total, 2))
    spec = re.sub(r"\s*-\s*", "-", spec)
    seen = set()
    for part in spec.split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            a, _, b = part.partition("-")
            start, end = _num(a, total), _num(b, total)
            if start > end:
                raise HTTPException(status_code=400, detail=f"The range {part} goes backwards. Write it as {end}-{start}.")
            rng = range(start, end + 1)
        else:
            rng = [_num(part, total)]
        for n in rng:
            if n < 1 or n > total:
                raise HTTPException(status_code=400, detail=f"Page {n} does not exist. This PDF has {total} page{'s' if total != 1 else ''}.")
            seen.add(n - 1)
    if not seen:
        raise HTTPException(status_code=400, detail="Please type the pages to crop, or leave the box empty for all pages.")
    return sorted(seen)


def _frac(value: str, name: str) -> float:
    try:
        v = float(value)
    except Exception:
        raise HTTPException(status_code=400, detail="The crop area could not be read. Please draw it again.")
    if not (0.0 <= v <= 1.0):
        raise HTTPException(status_code=400, detail="The crop area is outside the page. Please draw it again.")
    return v


@router.post("/crop-pdf")
def crop_pdf(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    left: str = Form("0"),
    top: str = Form("0"),
    right: str = Form("0"),
    bottom: str = Form("0"),
    pages: str = Form(""),
):
    """left/top/right/bottom = the share of the page (0 to 1, as the reader sees it) to cut away on that side."""
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported.")
    l, t, r, b = _frac(left, "left"), _frac(top, "top"), _frac(right, "right"), _frac(bottom, "bottom")
    if l + r > 1 - MIN_KEEP or t + b > 1 - MIN_KEEP:
        raise HTTPException(status_code=400, detail="The crop area is too small. Please keep more of the page.")
    if l == t == r == b == 0:
        raise HTTPException(status_code=400, detail="Please drag the crop frame to choose the area to keep.")

    job_id = str(uuid.uuid4())
    base = os.path.splitext(os.path.basename(file.filename))[0] or "document"
    in_path = os.path.join(UPLOAD_DIR, f"{job_id}_crop_in.pdf")
    out_path = os.path.join(OUTPUT_DIR, f"{job_id}_cropped.pdf")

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
        if doc.needs_pass:
            doc.close()
            raise HTTPException(status_code=400, detail="This PDF is password protected. Unlock it first, then try again.")

        targets = parse_pages(pages, doc.page_count)
        for idx in targets:
            page = doc[idx]
            vis = page.rect                                           # the page as the reader sees it
            w, h = vis.width, vis.height
            keep = fitz.Rect(vis.x0 + l * w, vis.y0 + t * h, vis.x1 - r * w, vis.y1 - b * h)
            own = (keep * page.derotation_matrix).normalize()         # back to the page's own (unturned) coordinates
            own = own + (page.cropbox_position.x, page.cropbox_position.y,
                         page.cropbox_position.x, page.cropbox_position.y)  # ... measured from the media box corner
            page.set_cropbox(own & page.mediabox)
        doc.save(out_path, deflate=True, garbage=3)
        doc.close()

        background_tasks.add_task(cleanup_files, in_path, out_path)
        return FileResponse(
            path=out_path,
            filename=f"{base}_cropped.pdf",
            media_type="application/pdf",
            headers={"X-Note": f"{len(targets)} page{'s' if len(targets) != 1 else ''} cropped.", "X-Output-Count": "1"},
        )
    except HTTPException:
        cleanup_files(in_path, out_path)
        raise
    except Exception as e:
        traceback.print_exc()
        cleanup_files(in_path, out_path)
        raise HTTPException(status_code=500, detail=f"Could not crop the PDF ({type(e).__name__}). Please try again.")
