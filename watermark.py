import io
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

from PIL import Image

from ocrpdf import parse_pages  # same "1, 3, 5-7, odd, even, last" page syntax as the other tools

router = APIRouter()

UPLOAD_DIR = "temp_uploads"
OUTPUT_DIR = "outputs"
os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(OUTPUT_DIR, exist_ok=True)

MAX_BYTES = 50 * 1024 * 1024
MAX_IMAGE_BYTES = 5 * 1024 * 1024
MAX_TEXT_LEN = 100
MAX_TILES = 400                    # safety cap so a tiny font + tile never creates thousands of objects per page
COLOR_RE = re.compile(r"^#?[0-9a-fA-F]{6}$")
POSITIONS = ("center", "tile", "top", "bottom")


def cleanup_files(*paths: str):
    for p in paths:
        try:
            if os.path.exists(p):
                os.remove(p)
        except Exception:
            pass


def _color(value: str):
    value = (value or "#999999").strip()
    if not COLOR_RE.match(value):
        raise HTTPException(status_code=400, detail="Please pick a valid colour.")
    value = value.lstrip("#")
    return tuple(int(value[i:i + 2], 16) / 255 for i in (0, 2, 4))


def _grid(page_rect, w, h, position, angle):
    """Centre points where the mark should be drawn, in the page as the reader sees it."""
    cx = (page_rect.x0 + page_rect.x1) / 2
    cy = (page_rect.y0 + page_rect.y1) / 2
    if position == "top":
        return [(cx, page_rect.y0 + max(h, 24) + 12)]
    if position == "bottom":
        return [(cx, page_rect.y1 - max(h, 24) - 12)]
    if position != "tile":
        return [(cx, cy)]
    # tile: a grid of marks with a gap between them, covering the whole page
    gap_x, gap_y = w * 0.6, h * 2.2
    step_x, step_y = w + gap_x, h + gap_y
    pts = []
    rows = int(page_rect.height / step_y) + 3
    cols = int(page_rect.width / step_x) + 3
    for r in range(-rows, rows + 1):
        for c in range(-cols, cols + 1):
            offset = step_x / 2 if r % 2 else 0       # stagger every other row
            x = cx + c * step_x + offset
            y = cy + r * step_y
            pts.append((x, y))
    # keep only marks whose centre is on (or just outside) the page
    margin = max(w, h)
    pts = [p for p in pts if page_rect.x0 - margin <= p[0] <= page_rect.x1 + margin and page_rect.y0 - margin <= p[1] <= page_rect.y1 + margin]
    return pts[:MAX_TILES]


def _prepare_image(data: bytes, opacity: float, angle: float):
    """Returns PNG bytes (with the opacity and rotation baked in) and the (width, height) in pixels."""
    try:
        img = Image.open(io.BytesIO(data))
        img.load()
    except Exception:
        raise HTTPException(status_code=400, detail="The watermark picture could not be opened. Use a PNG or JPG.")
    img = img.convert("RGBA")
    if img.width * img.height > 25_000_000:
        raise HTTPException(status_code=400, detail="The watermark picture is too large. Please use a smaller one.")
    alpha = img.getchannel("A").point(lambda a: int(a * opacity))
    img.putalpha(alpha)
    if angle % 360:
        img = img.rotate(angle, expand=True, resample=Image.BICUBIC)   # counter-clockwise, same as the text
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue(), img.size


@router.post("/watermark-pdf")
def watermark_pdf(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    mode: str = Form("text"),            # text | image
    text: str = Form("CONFIDENTIAL"),
    image: UploadFile = File(None),
    font_size: int = Form(60),           # text only, in points
    color: str = Form("#999999"),        # text only
    opacity: int = Form(30),             # 5-100 (percent visible)
    rotation: int = Form(45),            # degrees, counter-clockwise (45 = bottom-left to top-right)
    position: str = Form("center"),      # center | tile | top | bottom
    scale: int = Form(50),               # image only: width as % of the page width
    layer: str = Form("over"),           # over | under
    pages: str = Form(""),
):
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported.")
    mode = (mode or "text").strip().lower()
    if mode not in ("text", "image"):
        raise HTTPException(status_code=400, detail="Choose a text or picture watermark.")
    position = (position or "center").strip().lower()
    if position not in POSITIONS:
        raise HTTPException(status_code=400, detail="Please choose where the watermark goes.")
    layer = (layer or "over").strip().lower()
    overlay = layer != "under"
    opacity_f = min(100, max(5, opacity)) / 100.0
    angle = float(rotation) % 360
    font_size = min(200, max(8, font_size))
    scale = min(100, max(5, scale))

    rgb = _color(color)
    text = (text or "").strip()
    img_data = None
    if mode == "text":
        if not text:
            raise HTTPException(status_code=400, detail="Please type the watermark text.")
        if len(text) > MAX_TEXT_LEN:
            raise HTTPException(status_code=400, detail=f"The watermark text can be at most {MAX_TEXT_LEN} characters.")
        try:
            text.encode("cp1252")
        except UnicodeEncodeError:
            raise HTTPException(
                status_code=400,
                detail="Text watermarks support English and other Latin letters. For Hindi, Marathi or other scripts, make a picture of the text and use the picture watermark.",
            )
    else:
        if image is None or not image.filename:
            raise HTTPException(status_code=400, detail="Please choose a picture for the watermark.")
        img_data = image.file.read(MAX_IMAGE_BYTES + 1)
        if len(img_data) > MAX_IMAGE_BYTES:
            raise HTTPException(status_code=413, detail="The watermark picture is larger than 5 MB.")
        if not img_data:
            raise HTTPException(status_code=400, detail="The watermark picture is empty.")

    job_id = str(uuid.uuid4())
    base = os.path.splitext(os.path.basename(file.filename))[0] or "document"
    in_path = os.path.join(UPLOAD_DIR, f"{job_id}_wm_in.pdf")
    out_path = os.path.join(OUTPUT_DIR, f"{job_id}_wm.pdf")
    doc = None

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
            raise HTTPException(status_code=400, detail="This file could not be opened. It may be damaged. Try Repair PDF first.")
        if doc.needs_pass:
            raise HTTPException(status_code=400, detail="This PDF is password protected. Unlock it first, then try again.")

        total = doc.page_count
        targets = parse_pages(pages, total)

        png = None
        png_size = None
        if mode == "image":
            png, png_size = _prepare_image(img_data, opacity_f, angle)

        font = "helv"
        text_w = fitz.get_text_length(text, fontname=font, fontsize=font_size) if mode == "text" else 0

        for i in targets:
            page = doc[i]
            view = page.rect                                   # the page as the reader sees it (after any page rotation)
            to_raw = page.derotation_matrix                    # view coordinates -> coordinates PyMuPDF draws in
            page_rot = page.rotation

            if mode == "text":
                w, h = text_w, font_size
            else:
                pw = view.width * scale / 100.0
                ratio = png_size[1] / png_size[0]
                w, h = pw, pw * ratio
                # a rotated picture has a bigger bounding box, so fit it inside the page
                limit = min(view.width, view.height) * 0.95
                if max(w, h) > limit:
                    f = limit / max(w, h)
                    w, h = w * f, h * f

            for (x, y) in _grid(view, w, h, position, angle):
                centre = fitz.Point(x, y) * to_raw
                if mode == "text":
                    # baseline start so that the text is centred on (x, y)
                    start = fitz.Point(centre.x - w / 2, centre.y + font_size * 0.3)
                    morph = (centre, fitz.Matrix(angle + page_rot)) if (angle + page_rot) % 360 else None
                    page.insert_text(
                        start, text, fontsize=font_size, fontname=font, color=rgb,
                        fill_opacity=opacity_f, overlay=overlay, morph=morph,
                    )
                else:
                    # The picture is already rotated by `angle`; add the page rotation so it stays upright for the reader.
                    rect = fitz.Rect(centre.x - w / 2, centre.y - h / 2, centre.x + w / 2, centre.y + h / 2)
                    page.insert_image(rect, stream=png, overlay=overlay, rotate=(-page_rot) % 360, keep_proportion=True)

        doc.save(out_path, deflate=True, garbage=3)
        background_tasks.add_task(cleanup_files, out_path)

        n = len(targets)
        note = f"Added the watermark to {n} page{'s' if n != 1 else ''}."
        return FileResponse(
            path=out_path,
            filename=f"{base}_watermarked.pdf",
            media_type="application/pdf",
            headers={"X-Note": note, "X-Output-Count": "1"},
        )
    except HTTPException:
        cleanup_files(out_path)
        raise
    except Exception as e:
        traceback.print_exc()
        cleanup_files(out_path)
        raise HTTPException(status_code=500, detail=f"Could not add the watermark ({type(e).__name__}). Please try again.")
    finally:
        try:
            if doc is not None:
                doc.close()
        except Exception:
            pass
        cleanup_files(in_path)
