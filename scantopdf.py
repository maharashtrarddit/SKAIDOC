import io
import os
import json
import uuid
from typing import List

import numpy as np
from PIL import Image, ImageOps, ImageFilter
from fastapi import APIRouter, UploadFile, File, Form, HTTPException, BackgroundTasks
from fastapi.responses import FileResponse

try:
    import pymupdf as fitz  # PyMuPDF (newer name)
except ImportError:  # pragma: no cover
    import fitz  # PyMuPDF (older name)

try:  # optional: lets iPhone HEIC photos work if pillow-heif is installed
    from pillow_heif import register_heif_opener
    register_heif_opener()
except Exception:
    pass

router = APIRouter()

OUTPUT_DIR = "outputs"
os.makedirs(OUTPUT_DIR, exist_ok=True)

MAX_FILES = 30
MAX_EACH = 25 * 1024 * 1024
MAX_SIDE = 2600  # about 220 dpi on A4: sharp text, small file


def cleanup_files(*paths: str):
    for p in paths:
        try:
            if os.path.exists(p):
                os.remove(p)
        except Exception:
            pass


def flatten_light(img: Image.Image) -> Image.Image:
    """Even out shadows and make the paper white, like a scanner does."""
    w, h = img.size
    small = img.resize((max(1, w // 8), max(1, h // 8)), Image.BILINEAR)
    bg = small.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(4))
    bg = bg.resize((w, h), Image.BICUBIC)
    a = np.asarray(img, dtype=np.float32)
    b = np.maximum(np.asarray(bg, dtype=np.float32), 1.0)
    return Image.fromarray(np.clip(a / b * 255.0, 0, 255).astype("uint8"))


def levels(img: Image.Image) -> Image.Image:
    """Darken the ink a little and snap the (already flattened) paper to clean white."""
    a = np.asarray(img, dtype=np.float32)
    g = a.mean(axis=2) if a.ndim == 3 else a
    lo = min(float(np.percentile(g, 1)), 70.0)
    out = (a - lo) / max(1.0, 242.0 - lo)                    # 242 and above becomes pure white
    return Image.fromarray((np.clip(out, 0, 1) * 255).astype("uint8"))


def apply_filter(img: Image.Image, mode: str) -> Image.Image:
    if mode == "original":
        return img
    flat = flatten_light(img)
    if mode == "bw":
        gray = levels(flat.convert("L"))
        return gray.point(lambda v: 255 if v > 170 else 0).convert("1")
    out = levels(flat)                                       # "enhanced"
    return out.filter(ImageFilter.UnsharpMask(radius=1.6, percent=90, threshold=3))


def encode(img: Image.Image) -> bytes:
    buf = io.BytesIO()
    if img.mode == "1":
        img.save(buf, "PNG", optimize=True)
    else:
        img.save(buf, "JPEG", quality=86, optimize=True)
    return buf.getvalue()


@router.post("/scan-to-pdf")
def scan_to_pdf(
    background_tasks: BackgroundTasks,
    files: List[UploadFile] = File(...),
    rotations: str = Form("[]"),
    filter: str = Form("enhanced"),
    size: str = Form("a4"),
):
    if not files:
        raise HTTPException(status_code=400, detail="Please add at least one picture.")
    if len(files) > MAX_FILES:
        raise HTTPException(status_code=400, detail=f"Please use {MAX_FILES} pictures or fewer at a time.")
    if filter not in ("enhanced", "bw", "original"):
        filter = "enhanced"
    try:
        rots = [int(r) % 360 for r in json.loads(rotations or "[]")]
    except Exception:
        rots = []
    rots += [0] * (len(files) - len(rots))

    out_path = os.path.join(OUTPUT_DIR, f"{uuid.uuid4()}_scan.pdf")
    try:
        doc = fitz.open()
        for n, up in enumerate(files, start=1):
            raw = up.file.read()
            if len(raw) > MAX_EACH:
                raise HTTPException(status_code=413, detail=f"Picture {n} is larger than 25 MB.")
            try:
                img = Image.open(io.BytesIO(raw))
                img = ImageOps.exif_transpose(img).convert("RGB")
            except Exception:
                raise HTTPException(status_code=400, detail=f"Picture {n} ({up.filename}) could not be opened. Please use JPG, PNG or WEBP.")
            if rots[n - 1]:
                img = img.rotate(-rots[n - 1], expand=True)      # clockwise, as shown on screen
            img.thumbnail((MAX_SIDE, MAX_SIDE), Image.LANCZOS)
            data = encode(apply_filter(img, filter))

            w, h = img.size
            if size == "fit":
                pw, ph = 595.0, 595.0 * h / w
                page = doc.new_page(width=pw, height=ph)
                page.insert_image(page.rect, stream=data)
            else:                                                # A4, portrait or landscape to suit the photo
                pw, ph = (842.0, 595.0) if w > h else (595.0, 842.0)
                page = doc.new_page(width=pw, height=ph)
                m = 18
                page.insert_image(fitz.Rect(m, m, pw - m, ph - m), stream=data, keep_proportion=True)
        doc.save(out_path, deflate=True, garbage=3)
        count = doc.page_count
        doc.close()

        background_tasks.add_task(cleanup_files, out_path)
        return FileResponse(
            path=out_path,
            filename="scan.pdf",
            media_type="application/pdf",
            headers={"X-Note": f"{count} page{'s' if count != 1 else ''} created.", "X-Output-Count": "1"},
        )
    except HTTPException:
        cleanup_files(out_path)
        raise
    except Exception as e:
        cleanup_files(out_path)
        raise HTTPException(status_code=500, detail=f"Could not create the PDF: {e}")
