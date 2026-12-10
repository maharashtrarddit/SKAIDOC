"""PDF Forms: read the fields of a PDF, fill them, and add new fields."""
import json
import os
import uuid

import fitz  # PyMuPDF
from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from starlette.background import BackgroundTask

router = APIRouter()

OUTPUT_DIR = "outputs"
os.makedirs(OUTPUT_DIR, exist_ok=True)

MAX_BYTES = 50 * 1024 * 1024
MAX_PAGES = 100
MAX_NEW = 200
READ_ONLY, MULTILINE = 1, 4096

KINDS = {
    fitz.PDF_WIDGET_TYPE_TEXT: "text",
    fitz.PDF_WIDGET_TYPE_CHECKBOX: "checkbox",
    fitz.PDF_WIDGET_TYPE_RADIOBUTTON: "radio",
    fitz.PDF_WIDGET_TYPE_COMBOBOX: "select",
    fitz.PDF_WIDGET_TYPE_LISTBOX: "select",
}


def open_pdf(upload: UploadFile) -> fitz.Document:
    if not upload.filename or not upload.filename.lower().endswith(".pdf"):
        raise HTTPException(400, "Only PDF files are supported.")
    data = upload.file.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise HTTPException(413, "The file is larger than 50 MB.")
    try:
        doc = fitz.open(stream=data, filetype="pdf")
    except Exception:
        raise HTTPException(400, "This PDF could not be opened. It may be damaged.")
    if doc.needs_pass:
        raise HTTPException(400, "This PDF is password protected. Unlock it first.")
    if doc.page_count > MAX_PAGES:
        raise HTTPException(400, f"PDF Forms works with up to {MAX_PAGES} pages.")
    return doc


def on_state(widget) -> str:
    """The name a checkbox or radio button uses when it is ticked."""
    states = (widget.button_states() or {}).get("normal") or []
    return next((s for s in states if s != "Off"), "Yes")


def check_latin(text: str):
    try:
        text.encode("cp1252")
    except UnicodeEncodeError:
        raise HTTPException(
            400, "Form fields support English and other Latin letters only (not Hindi or Marathi)."
        )


@router.post("/forms-detect")
def detect_fields(file: UploadFile = File(...)):
    doc = open_pdf(file)
    try:
        fields = []
        for page in doc:
            width, height = page.rect.width, page.rect.height
            for w in page.widgets():
                kind = KINDS.get(w.field_type)
                if not kind:  # signature fields and push buttons are left alone
                    continue
                r = w.rect * page.rotation_matrix  # position as the page is displayed
                item = {
                    "id": w.xref,
                    "page": page.number,
                    "type": kind,
                    "name": w.field_name or "",
                    "x": r.x0 / width,
                    "y": r.y0 / height,
                    "w": r.width / width,
                    "h": r.height / height,
                    "size": w.text_fontsize or 0,
                    "readonly": bool(w.field_flags & READ_ONLY),
                }
                if kind in ("checkbox", "radio"):
                    item["on"] = on_state(w)
                    item["value"] = str(w.field_value) not in ("Off", "False", "", "None")
                    if kind == "radio":
                        item["value"] = doc.xref_get_key(w.xref, "AS")[1] == "/" + item["on"]
                else:
                    item["value"] = w.field_value if isinstance(w.field_value, str) else ""
                    if kind == "text":
                        item["multiline"] = bool(w.field_flags & MULTILINE)
                        item["max"] = w.text_maxlen or 0
                    else:
                        item["options"] = [
                            list(c) if isinstance(c, (list, tuple)) else [c, c]
                            for c in (w.choice_values or [])
                        ]
                fields.append(item)
        return {"fields": fields}
    finally:
        doc.close()


def set_button(doc, widget, ticked: bool):
    """Tick or untick a checkbox / radio button (radio groups share one value)."""
    state = on_state(widget)
    kind, parent = doc.xref_get_key(widget.xref, "Parent")
    owner = int(parent.split()[0]) if kind == "xref" else widget.xref
    doc.xref_set_key(widget.xref, "AS", f"/{state}" if ticked else "/Off")
    if ticked:
        doc.xref_set_key(owner, "V", f"/{state}")
    elif widget.field_type == fitz.PDF_WIDGET_TYPE_CHECKBOX:
        doc.xref_set_key(owner, "V", "/Off")


def fill_existing(doc, values: dict):
    done_off = []
    for page in doc:
        for w in page.widgets():
            key = str(w.xref)
            if key not in values or w.field_flags & READ_ONLY:
                continue
            kind, value = KINDS.get(w.field_type), values[key]
            if kind in ("checkbox", "radio"):
                set_button(doc, w, bool(value))
                if kind == "radio" and not value:
                    done_off.append(w.xref)
            elif kind:
                text = str(value)
                check_latin(text)
                w.field_value = text
                w.update()
    # a radio group with nothing selected needs its shared value cleared
    for xref in done_off:
        t, parent = doc.xref_get_key(xref, "Parent")
        if t != "xref":
            continue
        owner = int(parent.split()[0])
        kids = doc.xref_get_key(owner, "Kids")[1].strip("[]").split()[::3]
        if all(doc.xref_get_key(int(k), "AS")[1] == "/Off" for k in kids):
            doc.xref_set_key(owner, "V", "/Off")


def add_fields(doc, new_fields: list):
    used = {w.field_name for page in doc for w in page.widgets()}
    for n, f in enumerate(new_fields, 1):
        kind = f.get("type")
        if kind not in ("text", "multiline", "checkbox", "select"):
            raise HTTPException(400, "Unknown field type.")
        index = int(f["page"])
        if not 0 <= index < doc.page_count:
            raise HTTPException(400, "A field is on a page that does not exist.")
        page = doc[index]
        x, y, w, h = (min(1.0, max(0.0, float(f[k]))) for k in ("x", "y", "w", "h"))
        width, height = page.rect.width, page.rect.height
        shown = fitz.Rect(x * width, y * height, (x + w) * width, (y + h) * height)
        if shown.is_empty:
            raise HTTPException(400, "A field is too small.")

        base = str(f.get("name") or f"field{n}").replace(".", "_").strip()[:60] or f"field{n}"
        name, i = base, 2
        while name in used:
            name, i = f"{base}_{i}", i + 1
        used.add(name)

        widget = fitz.Widget()
        widget.field_name = name
        widget.rect = shown * page.derotation_matrix
        widget.border_color = (0.45, 0.45, 0.55)
        widget.border_width = 0.8
        widget.text_font = "Helv"
        widget.text_fontsize = 11 if kind == "multiline" else min(12, shown.height * 0.7)

        if kind == "checkbox":
            widget.field_type = fitz.PDF_WIDGET_TYPE_CHECKBOX
            widget.field_value = bool(f.get("value"))
        elif kind == "select":
            options = [str(o).strip() for o in f.get("options", []) if str(o).strip()]
            if not options:
                raise HTTPException(400, f'Add at least one choice to the dropdown "{base}".')
            for o in options:
                check_latin(o)
            widget.field_type = fitz.PDF_WIDGET_TYPE_COMBOBOX
            widget.choice_values = options
            value = f.get("value")
            widget.field_value = value if value in options else options[0]
        else:
            widget.field_type = fitz.PDF_WIDGET_TYPE_TEXT
            if kind == "multiline":
                widget.field_flags = MULTILINE
            value = str(f.get("value") or "")
            check_latin(value)
            widget.field_value = value

        page.add_widget(widget)
        if page.rotation:  # keep the text upright on rotated pages
            doc.xref_set_key(widget.xref, "MK/R", str(page.rotation))
            if kind != "checkbox":
                widget = page.load_widget(widget.xref)
                widget.update()


@router.post("/forms-save")
def save_form(
    file: UploadFile = File(...),
    values: str = Form("{}"),
    new_fields: str = Form("[]"),
    flatten: bool = Form(False),
):
    try:
        values_in, new_in = json.loads(values), json.loads(new_fields)
        assert isinstance(values_in, dict) and isinstance(new_in, list)
    except Exception:
        raise HTTPException(400, "The form data could not be read.")
    if len(new_in) > MAX_NEW:
        raise HTTPException(400, f"You can add up to {MAX_NEW} fields at a time.")

    doc = open_pdf(file)
    out = os.path.join(OUTPUT_DIR, f"{uuid.uuid4()}.pdf")
    try:
        fill_existing(doc, values_in)
        add_fields(doc, new_in)
        if flatten:
            doc.bake(annots=False, widgets=True)
        doc.save(out, garbage=3, deflate=True)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, f"Could not save the form: {e}")
    finally:
        doc.close()

    base = os.path.splitext(file.filename)[0]
    return FileResponse(
        out,
        media_type="application/pdf",
        filename=f"{base}_{'filled' if flatten else 'form'}.pdf",
        background=BackgroundTask(os.remove, out),
    )
