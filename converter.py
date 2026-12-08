import os
import re
import time

import fitz  # PyMuPDF
from docx import Document
from docx.oxml.ns import qn
from docx.shared import Pt

# ---------------------------------------------------------------------------
# Settings
# ---------------------------------------------------------------------------

# Models are tried in order. Override on Render with an env var, e.g.
#   GEMINI_MODELS=gemini-2.5-flash,gemini-2.5-flash-lite
# If every listed model returns 404, the code auto-discovers a working Flash model.
MODELS = [
    m.strip()
    for m in os.environ.get("GEMINI_MODELS", "gemini-3.5-flash-lite,gemini-3.5-flash").split(",")
    if m.strip()
]

RENDER_DPI = 150          # lower = less memory on Render
MAX_RETRIES = 3           # per model, only for 429/5xx type errors
DEVANAGARI_FONT = "Mangal"  # complex-script font used by Word for Marathi/Hindi

# Font names (lowercase fragments) of old non-Unicode Marathi/Hindi fonts.
LEGACY_FONT_HINTS = (
    "kruti", "shivaji", "devlys", "dvb", "dvt", "walkman", "chanakya",
    "preeti", "sulekha", "agra", "shree", "dv-", "apple", "akruti",
)

PROMPT = (
    "Extract all text from this document page accurately in its original language "
    "(including Marathi, Hindi, or English). Fix any broken legacy font characters into clean Unicode text. "
    "Preserve the document structure using basic Markdown: "
    "use '# ' for main titles, '## ' for section headings, and '- ' for bullet points. "
    "Format tables cleanly as rows separated by ' | '. "
    "Output ONLY the extracted content with no extra commentary."
)

_client = None


def get_client():
    """Create the Gemini client lazily so a missing key doesn't crash app startup."""
    global _client
    if _client is None:
        from google import genai

        api_key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
        if not api_key:
            raise RuntimeError(
                "Gemini API key not found. Set GEMINI_API_KEY (or GOOGLE_API_KEY) "
                "in the Render Environment tab."
            )
        _client = genai.Client(api_key=api_key)
    return _client


# ---------------------------------------------------------------------------
# PDF type detection
# ---------------------------------------------------------------------------

def has_devanagari_or_broken_font(text: str) -> bool:
    """True if text has Devanagari, replacement chars, or looks like legacy-font gibberish."""
    if re.search(r"[\u0900-\u097F]", text):
        return True
    if "\ufffd" in text:
        return True

    letters = sum(ch.isalpha() for ch in text)
    if letters == 0:
        return True
    # Legacy Marathi/Hindi fonts come out as accented Latin / symbol soup.
    accented = len(re.findall(r"[\u0080-\u00ff]", text))
    symbols = len(re.findall(r"[^\w\s.,;:!?()\-'\"/%&@#$+=\[\]{}<>*]", text))
    if accented / max(letters, 1) > 0.05 or symbols / max(len(text), 1) > 0.15:
        return True
    return False


def uses_legacy_font(doc) -> bool:
    """Check embedded font names for known non-Unicode Indic fonts."""
    seen = set()
    for page in doc:
        for font in page.get_fonts():
            name = (font[3] or "").lower()
            if name in seen:
                continue
            seen.add(name)
            if any(hint in name for hint in LEGACY_FONT_HINTS):
                return True
    return False


def is_clean_english_digital_pdf(pdf_path: str) -> bool:
    """True only if the whole PDF is clean, English, text-based (safe for pdf2docx)."""
    doc = fitz.open(pdf_path)
    try:
        if uses_legacy_font(doc):
            return False

        texts = [page.get_text().strip() for page in doc]
        if not texts:
            return False

        # Any scanned (image-only) pages? Then send the whole file to AI.
        empty_pages = sum(1 for t in texts if len(t) < 20)
        if empty_pages / len(texts) > 0.2:
            return False

        total_text = "\n".join(texts)
        if len(total_text) <= 50 or has_devanagari_or_broken_font(total_text):
            return False
        return True
    finally:
        doc.close()


def convert_digital_pdf(pdf_path: str, docx_path: str):
    """Converts standard English text-based PDFs directly to Word."""
    from pdf2docx import Converter

    cv = Converter(pdf_path)
    try:
        cv.convert(docx_path, start=0, end=None)
    finally:
        cv.close()


# ---------------------------------------------------------------------------
# Gemini extraction
# ---------------------------------------------------------------------------

_discovered_models = None


def discover_models():
    """Ask the API which Flash models this key can call (used only if the configured ones 404)."""
    global _discovered_models
    if _discovered_models is None:
        found = []
        try:
            for m in get_client().models.list():
                name = (m.name or "").replace("models/", "")
                actions = getattr(m, "supported_actions", None) or []
                if "flash" in name and "generateContent" in actions:
                    if not any(x in name for x in ("image", "tts", "live", "audio", "preview-")):
                        found.append(name)
        except Exception as e:
            print(f"Model discovery failed: {e}")
        # prefer newest-looking names and lite variants first (cheapest/fastest for OCR)
        _discovered_models = sorted(found, reverse=True)
        print(f"Discovered models: {_discovered_models}")
    return _discovered_models


def _try_model(model_name: str, img_bytes: bytes, errors: list, prompt: str = None):
    from google.genai import types

    client = get_client()
    for attempt in range(MAX_RETRIES):
        try:
            resp = client.models.generate_content(
                model=model_name,
                contents=[
                    types.Part.from_bytes(data=img_bytes, mime_type="image/png"),
                    prompt or PROMPT,
                ],
            )
            if resp.text:
                return resp.text
            errors.append(f"{model_name}: empty response (blocked or no text)")
            return None
        except Exception as e:
            msg = str(e)
            errors.append(f"{model_name} (try {attempt + 1}): {msg[:200]}")
            print(f"Model {model_name} failed (try {attempt + 1}): {msg}")
            retryable = any(
                k in msg for k in ("429", "500", "503", "RESOURCE_EXHAUSTED", "UNAVAILABLE")
            )
            if retryable and attempt < MAX_RETRIES - 1:
                time.sleep(2 ** (attempt + 1))  # 2s, 4s
                continue
            return None
    return None


_working_model = None  # remember the model that worked, to skip failed ones on later pages


def extract_page_text(img_bytes: bytes, prompt: str = None) -> str:
    """Send one page image to Gemini. Tries configured models, then auto-discovered
    ones if they were retired (404). Raises an error containing the real reasons."""
    global _working_model
    errors = []
    tried = set()

    candidates = ([_working_model] if _working_model else []) + MODELS
    for model_name in candidates:
        if model_name in tried:
            continue
        tried.add(model_name)
        text = _try_model(model_name, img_bytes, errors, prompt)
        if text:
            _working_model = model_name
            return text

    if any("404" in e or "NOT_FOUND" in e for e in errors):
        for model_name in discover_models():
            if model_name in tried:
                continue
            tried.add(model_name)
            text = _try_model(model_name, img_bytes, errors, prompt)
            if text:
                _working_model = model_name
                return text

    raise RuntimeError("AI extraction failed: " + " | ".join(errors))


# ---------------------------------------------------------------------------
# Markdown -> Word helpers
# ---------------------------------------------------------------------------

def strip_fences(text: str) -> str:
    """Remove ```markdown ... ``` wrappers Gemini sometimes adds."""
    t = text.strip()
    t = re.sub(r"^```[a-zA-Z]*\s*\n", "", t)
    t = re.sub(r"\n```\s*$", "", t)
    return t


def clean_inline(text: str) -> str:
    """Remove leftover markdown emphasis markers."""
    text = text.replace("**", "").replace("__", "")
    return text.strip()


def is_table_line(line: str) -> bool:
    return "|" in line


def is_separator_row(cells) -> bool:
    return all(re.fullmatch(r":?-{2,}:?", c.strip()) or not c.strip() for c in cells) and any(
        c.strip() for c in cells
    )


def split_row(line: str):
    line = line.strip()
    if line.startswith("|"):
        line = line[1:]
    if line.endswith("|"):
        line = line[:-1]
    return [clean_inline(c) for c in line.split("|")]


def add_table(word_doc, rows):
    rows = [r for r in rows if not is_separator_row(r)]
    if not rows:
        return
    cols = max(len(r) for r in rows)
    table = word_doc.add_table(rows=0, cols=cols)
    table.style = "Table Grid"
    for r in rows:
        cells = table.add_row().cells
        for i in range(cols):
            cells[i].text = r[i] if i < len(r) else ""


def set_complex_font(style, font_name: str):
    """Make Word use a proper Devanagari font for Marathi/Hindi text."""
    rpr = style.element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = rpr.makeelement(qn("w:rFonts"), {})
        rpr.append(rfonts)
    rfonts.set(qn("w:cs"), font_name)
    rfonts.set(qn("w:eastAsia"), font_name)


def prepare_document() -> Document:
    word_doc = Document()
    for style_name in ("Normal", "Heading 1", "Heading 2", "Heading 3", "List Bullet"):
        try:
            set_complex_font(word_doc.styles[style_name], DEVANAGARI_FONT)
        except KeyError:
            pass
    word_doc.styles["Normal"].font.size = Pt(11)
    return word_doc


def add_markdown_to_doc(word_doc, text: str):
    """Convert Gemini's light markdown into headings, bullets, paragraphs and real tables."""
    table_rows = []

    def flush_table():
        nonlocal table_rows
        if table_rows:
            add_table(word_doc, table_rows)
            table_rows = []

    for raw in strip_fences(text).splitlines():
        line = raw.strip()
        if not line:
            flush_table()
            continue

        if is_table_line(line):
            table_rows.append(split_row(line))
            continue
        flush_table()

        if line.startswith("### "):
            word_doc.add_heading(clean_inline(line[4:]), level=3)
        elif line.startswith("## "):
            word_doc.add_heading(clean_inline(line[3:]), level=2)
        elif line.startswith("# "):
            word_doc.add_heading(clean_inline(line[2:]), level=1)
        elif line.startswith("- ") or line.startswith("* "):
            word_doc.add_paragraph(clean_inline(line[2:]), style="List Bullet")
        else:
            word_doc.add_paragraph(clean_inline(line))

    flush_table()


def convert_with_gemini_ai(pdf_path: str, docx_path: str):
    """Uses Gemini Vision AI for accurate English, Marathi, and Hindi OCR into .docx."""
    pdf_doc = fitz.open(pdf_path)
    try:
        word_doc = prepare_document()
        total = len(pdf_doc)

        for page_num in range(total):
            print(f"AI processing page {page_num + 1}/{total}")
            pix = pdf_doc[page_num].get_pixmap(dpi=RENDER_DPI)
            img_bytes = pix.tobytes("png")
            pix = None  # free memory early

            try:
                extracted_text = extract_page_text(img_bytes)
            except RuntimeError as e:
                raise RuntimeError(f"Page {page_num + 1}: {e}") from e

            add_markdown_to_doc(word_doc, extracted_text)

            if page_num < total - 1:
                word_doc.add_page_break()

        word_doc.save(docx_path)
    finally:
        pdf_doc.close()


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def process_pdf_to_word(pdf_path: str, docx_path: str) -> str:
    """Tries standard conversion first, automatically falls back to Gemini AI if pdf2docx crashes."""
    if is_clean_english_digital_pdf(pdf_path):
        try:
            convert_digital_pdf(pdf_path, docx_path)
            return "standard"
        except Exception as e:
            print(f"pdf2docx failed ({e}), falling back to Gemini AI...")
            convert_with_gemini_ai(pdf_path, docx_path)
            return "ai_fallback"
    else:
        convert_with_gemini_ai(pdf_path, docx_path)
        return "ai_ocr"
