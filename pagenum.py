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
MARGIN = 30                       # distance from the page edge, in points
SIZES = {"small": 10, "medium": 12, "large": 16}
FORMATS = {
    "n": "{n}",
    "page": "Page {n}",
    "of": "Page {n} of {total}",
    "slash": "{n} / {total}",
    "dash": "- {n} -",
}
POSITIONS = ("bottom-center", "bottom-right", "bottom-left", "top-center", "top-right", "top-left")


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
        raise HTTPException(status_code=400, detail=f"\u201c{token.strip()}\u201d is not a page number. Use numbers like 2-last or 1, 3, 5-7.")
    return int(t)


def parse_pages(spec: str, total: int):
    """'' -> every page. '2-last' / '1, 3, 5-7' -> those pages. Returns sorted zero-based indexes."""
    spec = (spec or "").replace("\u2013", "-").replace("\u2014", "-").replace(";", ",").strip()
    if not spec or spec.lower() == "all":
        return list(range(total))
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
        raise HTTPException(status_code=400, detail="Please type the pages to number, or leave the box empty for all pages.")
    return sorted(seen)


@router.post("/add-page-numbers")
def add_page_numbers(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    position: str = Form("bottom-center"),
    style: str = Form("n"),
    size: str = Form("medium"),
    start: str = Form(""),
    pages: str = Form(""),
):
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported.")
    if position not in POSITIONS:
        position = "bottom-center"
    fmt = FORMATS.get(style, FORMATS["n"])
    fontsize = SIZES.get(size, SIZES["medium"])
    start = (start or "").strip()
    if start in ("",):
        first = 1
    elif start.lstrip("-").isdigit() and -9999 <= int(start) <= 99999:
        first = int(start)
    else:
        raise HTTPException(status_code=400, detail="The first number must be a whole number, like 1.")

    job_id = str(uuid.uuid4())
    base = os.path.splitext(os.path.basename(file.filename))[0] or "document"
    in_path = os.path.join(UPLOAD_DIR, f"{job_id}_num_in.pdf")
    out_path = os.path.join(OUTPUT_DIR, f"{job_id}_numbered.pdf")

    try:
        size_read = 0
        with open(in_path, "wb") as buf:
            while True:
                chunk = file.file.read(1024 * 1024)
                if not chunk:
                    break
                size_read += len(chunk)
                if size_read > MAX_BYTES:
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
        last_number = first + len(targets) - 1
        horiz = position.split("-")[1]
        vert = position.split("-")[0]

        for count, idx in enumerate(targets):
            page = doc[idx]
            text = fmt.format(n=first + count, total=last_number)
            width = fitz.get_text_length(text, fontname="helv", fontsize=fontsize)
            r = page.rect                                  # the page as the reader sees it (rotation applied)
            x = {"left": r.x0 + MARGIN, "center": (r.x0 + r.x1 - width) / 2, "right": r.x1 - MARGIN - width}[horiz]
            y = r.y1 - MARGIN if vert == "bottom" else r.y0 + MARGIN + fontsize
            point = fitz.Point(x, y) * page.derotation_matrix      # back to the page's own coordinate system
            page.insert_text(point, text, fontsize=fontsize, fontname="helv", color=(0.15, 0.15, 0.15),
                             rotate=page.rotation)
        doc.save(out_path, deflate=True, garbage=3)
        doc.close()

        background_tasks.add_task(cleanup_files, in_path, out_path)
        return FileResponse(
            path=out_path,
            filename=f"{base}_numbered.pdf",
            media_type="application/pdf",
            headers={"X-Note": f"Numbers added to {len(targets)} page{'s' if len(targets) != 1 else ''}.", "X-Output-Count": "1"},
        )
    except HTTPException:
        cleanup_files(in_path, out_path)
        raise
    except Exception as e:
        traceback.print_exc()
        cleanup_files(in_path, out_path)
        raise HTTPException(status_code=500, detail=f"Could not add the page numbers ({type(e).__name__}). Please try again.")
