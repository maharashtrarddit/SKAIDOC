import io
import os
import re
import shutil
import tempfile
import zipfile

import fitz  # PyMuPDF
from fastapi import APIRouter, BackgroundTasks, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse

# reuse the Gemini reader and helpers from converter.py
from converter import (
    clean_inline,
    extract_page_text,
    is_separator_row,
    split_row,
    strip_fences,
    uses_legacy_font,
)

router = APIRouter()

MAX_FILE_MB = 50
MAX_IMAGE_PAGES = 200
MAX_PPT_PAGES = 100
MAX_AI_PAGES = 40  # AI reading is one API call per page; keep requests short enough for Render

PPTX_MIME = "application/vnd.openxmlformats-officedocument.presentationml.presentation"
XLSX_MIME = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"

TABLE_PROMPT = (
    "Extract all text and tables from this document page accurately in its original language "
    "(including Marathi, Hindi, or English). Fix any broken legacy font characters into clean Unicode text. "
    "Write every table row on its own line with cells separated by ' | '. "
    "Write all other text as plain lines. Do not use markdown headings, bold or code fences. "
    "Output ONLY the extracted content with no extra commentary."
)


# ---------------------------------------------------------------------------
# shared helpers
# ---------------------------------------------------------------------------

def _open(src: str):
    try:
        doc = fitz.open(src)
    except Exception:
        raise ValueError("Could not read this PDF. The file may be damaged.")
    if doc.needs_pass:
        doc.close()
        raise ValueError("This PDF is password protected. Remove the password first.")
    if len(doc) == 0:
        doc.close()
        raise ValueError("This PDF has no pages.")
    return doc


def _run(file: UploadFile, background: BackgroundTasks, worker):
    """Save the upload, run worker(src, tmpdir, base) -> (path, filename, mime, headers), return the file."""
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported.")

    tmpdir = tempfile.mkdtemp(prefix="skaidoc_export_")
    try:
        base = os.path.splitext(os.path.basename(file.filename))[0]
        base = re.sub(r'[\\/:*?"<>|]+', "_", base).strip() or "document"

        src = os.path.join(tmpdir, "input.pdf")
        with open(src, "wb") as dst:
            shutil.copyfileobj(file.file, dst)
        if os.path.getsize(src) > MAX_FILE_MB * 1024 * 1024:
            raise ValueError(f"File is too large (max {MAX_FILE_MB} MB).")

        out_path, out_name, mime, headers = worker(src, tmpdir, base)
    except ValueError as e:
        shutil.rmtree(tmpdir, ignore_errors=True)
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        shutil.rmtree(tmpdir, ignore_errors=True)
        raise HTTPException(status_code=500, detail=f"Conversion failed: {e}")

    background.add_task(shutil.rmtree, tmpdir, True)
    return FileResponse(out_path, media_type=mime, filename=out_name, headers=headers)


# ---------------------------------------------------------------------------
# PDF -> Image
# ---------------------------------------------------------------------------

def _to_images(src, tmpdir, base, fmt, dpi):
    fmt = (fmt or "jpg").lower()
    if fmt not in ("jpg", "png"):
        raise ValueError("Image format must be JPG or PNG.")
    dpi = max(72, min(int(dpi), 300))

    doc = _open(src)
    try:
        n = len(doc)
        if n > MAX_IMAGE_PAGES:
            raise ValueError(f"This PDF has {n} pages. The limit is {MAX_IMAGE_PAGES}. Split it first.")
        paths = []
        for i in range(n):
            pix = doc[i].get_pixmap(dpi=dpi, alpha=False)
            path = os.path.join(tmpdir, f"img_{i}.{fmt}")
            if fmt == "jpg":
                pix.save(path, output="jpeg", jpg_quality=90)
            else:
                pix.save(path, output="png")
            pix = None
            paths.append(path)
    finally:
        doc.close()

    headers = {"X-Output-Count": str(len(paths))}
    mime = "image/jpeg" if fmt == "jpg" else "image/png"
    if len(paths) == 1:
        return paths[0], f"{base}.{fmt}", mime, headers

    zpath = os.path.join(tmpdir, "images.zip")
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_STORED) as z:  # images are already compressed
        for i, p in enumerate(paths, 1):
            z.write(p, arcname=f"{base}_page_{i}.{fmt}")
    return zpath, f"{base}_images.zip", "application/zip", headers


@router.post("/pdf-to-image")
def pdf_to_image(
    background: BackgroundTasks,
    file: UploadFile = File(...),
    fmt: str = Form("jpg"),
    dpi: int = Form(150),
):
    return _run(file, background, lambda s, t, b: _to_images(s, t, b, fmt, dpi))


# ---------------------------------------------------------------------------
# PDF -> PowerPoint
# ---------------------------------------------------------------------------

_CTRL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")


def _font_for(pdf_font: str, text: str) -> str:
    if re.search(r"[\u0900-\u097F]", text):
        return "Mangal"
    f = (pdf_font or "").lower()
    if "times" in f or ("serif" in f and "sans" not in f):
        return "Times New Roman"
    if "arial" in f or "helvet" in f:
        return "Arial"
    if "courier" in f or "mono" in f:
        return "Courier New"
    return "Calibri"


def _add_page_image(slide, page, prs, dpi=150):
    pix = page.get_pixmap(dpi=dpi, alpha=False)
    data = pix.tobytes("jpeg", jpg_quality=85)
    slide.shapes.add_picture(io.BytesIO(data), 0, 0, prs.slide_width, prs.slide_height)


def _to_pptx(src, tmpdir, base, mode):
    from pptx import Presentation
    from pptx.dml.color import RGBColor
    from pptx.util import Emu, Pt

    if mode not in ("editable", "image"):
        raise ValueError("Unknown slide type.")

    doc = _open(src)
    try:
        n = len(doc)
        if n > MAX_PPT_PAGES:
            raise ValueError(f"This PDF has {n} pages. The limit is {MAX_PPT_PAGES}. Split it first.")

        note = ""
        if mode == "editable" and uses_legacy_font(doc):
            mode = "image"
            note = "Old Marathi/Hindi font detected, so image slides were used to keep the text readable."

        prs = Presentation()
        first = doc[0].rect
        prs.slide_width = Emu(int(first.width * 12700))
        prs.slide_height = Emu(int(first.height * 12700))
        blank = prs.slide_layouts[6]
        image_pages = 0

        for page in doc:
            slide = prs.slides.add_slide(blank)
            d = page.get_text("dict") if mode == "editable" else None
            chars = 0
            if d:
                chars = sum(
                    len(s["text"]) for b in d["blocks"] if b["type"] == 0
                    for l in b["lines"] for s in l["spans"]
                )
            if mode == "image" or page.rotation or chars < 10:
                _add_page_image(slide, page, prs)
                image_pages += 1
                continue

            sx = prs.slide_width / page.rect.width
            sy = prs.slide_height / page.rect.height

            for b in d["blocks"]:  # pictures first, so text sits on top
                if b["type"] != 1:
                    continue
                x0, y0, x1, y1 = b["bbox"]
                try:
                    slide.shapes.add_picture(
                        io.BytesIO(b["image"]), Emu(int(x0 * sx)), Emu(int(y0 * sy)),
                        Emu(max(int((x1 - x0) * sx), 1)), Emu(max(int((y1 - y0) * sy), 1)),
                    )
                except Exception:
                    pass  # unsupported picture type, skip it

            for b in d["blocks"]:
                if b["type"] != 0:
                    continue
                x0, y0, x1, y1 = b["bbox"]
                tb = slide.shapes.add_textbox(
                    Emu(int(x0 * sx)), Emu(int(y0 * sy)),
                    Emu(max(int((x1 - x0) * sx), 1)), Emu(max(int((y1 - y0) * sy), 1)),
                )
                tf = tb.text_frame
                tf.word_wrap = False
                tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
                first_line = True
                for line in b["lines"]:
                    para = tf.paragraphs[0] if first_line else tf.add_paragraph()
                    first_line = False
                    for sp in line["spans"]:
                        text = _CTRL.sub("", sp["text"])
                        if not text:
                            continue
                        run = para.add_run()
                        run.text = text
                        f = run.font
                        f.size = Pt(max(1.0, min(round(sp["size"] * sy / 12700, 1), 400.0)))
                        f.name = _font_for(sp.get("font", ""), text)
                        f.bold = bool(sp["flags"] & 16) or "bold" in sp.get("font", "").lower()
                        f.italic = bool(sp["flags"] & 2)
                        c = sp.get("color", 0)
                        f.color.rgb = RGBColor((c >> 16) & 255, (c >> 8) & 255, c & 255)

        if mode == "editable" and image_pages:
            note = f"{image_pages} page(s) had no selectable text and were added as pictures."

        out = os.path.join(tmpdir, "output.pptx")
        prs.save(out)
    finally:
        doc.close()

    return out, f"{base}.pptx", PPTX_MIME, {"X-Note": note}


@router.post("/pdf-to-ppt")
def pdf_to_ppt(
    background: BackgroundTasks,
    file: UploadFile = File(...),
    mode: str = Form("editable"),
):
    return _run(file, background, lambda s, t, b: _to_pptx(s, t, b, mode))


# ---------------------------------------------------------------------------
# PDF -> Excel
# ---------------------------------------------------------------------------

_NUM = re.compile(r"^-?(?:0|[1-9]\d{0,2}(?:,\d{3})+|[1-9]\d*)(?:\.\d+)?$")


def _coerce(v):
    """Turn plain numbers into real numbers; keep everything else (codes like 007) as text."""
    if v is None:
        return ""
    s = str(v).strip()
    if _NUM.match(s):
        try:
            clean = s.replace(",", "")
            return float(clean) if "." in clean else int(clean)
        except ValueError:
            pass
    return s


def _sheet_name(wb, wanted: str) -> str:
    name = re.sub(r"[\[\]:*?/\\]", "_", wanted)[:31] or "Sheet"
    if name not in wb.sheetnames:
        return name
    k = 2
    while f"{name[:28]}_{k}" in wb.sheetnames:
        k += 1
    return f"{name[:28]}_{k}"


def _write_rows(ws, rows, header=False):
    from openpyxl.styles import Alignment, Font
    from openpyxl.utils import get_column_letter

    widths = {}
    for r in rows:
        ws.append([_coerce(c) for c in r])
        for i, c in enumerate(r, 1):
            widest = max((len(x) for x in str(c).split("\n")), default=0)
            widths[i] = max(widths.get(i, 0), widest)
    for i, w in widths.items():
        ws.column_dimensions[get_column_letter(i)].width = min(60, max(10, w + 2))
    for row in ws.iter_rows():
        for cell in row:
            cell.alignment = Alignment(wrap_text=True, vertical="top")
    if header and ws.max_row > 1:
        for cell in ws[1]:
            cell.font = Font(bold=True)


def _parse_ai_rows(text: str):
    rows = []
    for raw in strip_fences(text).splitlines():
        line = re.sub(r"^\s*(#{1,6}\s+|[-*]\s+)", "", raw).strip()
        if not line:
            continue
        if "|" in line:
            cells = split_row(line)
            if is_separator_row(cells):
                continue
            rows.append(cells)
        else:
            rows.append([clean_inline(line)])
    return rows


def _to_xlsx(src, tmpdir, base, method):
    from openpyxl import Workbook

    if method not in ("auto", "ai"):
        raise ValueError("Unknown reading method.")

    doc = _open(src)
    try:
        n = len(doc)
        scanned = sum(1 for p in doc if len(p.get_text().strip()) < 20) / n > 0.5
        legacy = uses_legacy_font(doc)
        use_ai = method == "ai" or legacy or scanned

        wb = Workbook()
        wb.remove(wb.active)
        note = ""

        if not use_ai:
            for pno, page in enumerate(doc, 1):
                try:
                    tables = page.find_tables().tables
                except Exception:
                    tables = []
                for ti, tab in enumerate(tables, 1):
                    rows = [["" if c is None else str(c) for c in r] for r in tab.extract()]
                    rows = [r for r in rows if any(c.strip() for c in r)]
                    if rows:
                        ws = wb.create_sheet(_sheet_name(wb, f"P{pno}_T{ti}"))
                        _write_rows(ws, rows, header=True)
            if not wb.sheetnames:  # no table lines found: keep the text, one sheet per page
                for pno, page in enumerate(doc, 1):
                    lines = [l.strip() for l in page.get_text("text").splitlines() if l.strip()]
                    if lines:
                        ws = wb.create_sheet(_sheet_name(wb, f"Page {pno}"))
                        _write_rows(ws, [[l] for l in lines])
                note = "No table borders were detected, so the text was placed line by line. Try AI reading for better tables."
        else:
            if n > MAX_AI_PAGES:
                raise ValueError(
                    f"AI reading supports up to {MAX_AI_PAGES} pages at a time (this PDF has {n}). Split it first."
                )
            for pno, page in enumerate(doc, 1):
                pix = page.get_pixmap(dpi=150)
                img = pix.tobytes("png")
                pix = None
                try:
                    text = extract_page_text(img, TABLE_PROMPT)
                except RuntimeError as e:
                    raise RuntimeError(f"Page {pno}: {e}") from e
                rows = _parse_ai_rows(text)
                if rows:
                    ws = wb.create_sheet(_sheet_name(wb, f"Page {pno}"))
                    _write_rows(ws, rows)
            if legacy and method != "ai":
                note = "Old Marathi/Hindi font detected, so AI reading was used."
            elif scanned and method != "ai":
                note = "This looks like a scanned PDF, so AI reading was used."

        if not wb.sheetnames:
            raise ValueError("No tables or text could be found in this PDF.")
        out = os.path.join(tmpdir, "output.xlsx")
        wb.save(out)
    finally:
        doc.close()

    return out, f"{base}.xlsx", XLSX_MIME, {"X-Note": note}


@router.post("/pdf-to-excel")
def pdf_to_excel(
    background: BackgroundTasks,
    file: UploadFile = File(...),
    method: str = Form("auto"),
):
    return _run(file, background, lambda s, t, b: _to_xlsx(s, t, b, method))
