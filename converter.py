import os
import fitz  # PyMuPDF
from pdf2docx import Converter
from docx import Document
from google import genai
from google.genai import types

# Initialize Gemini client (automatically reads GEMINI_API_KEY from environment)
client = genai.Client()


def is_digital_pdf(pdf_path: str) -> bool:
    """Checks if the PDF contains selectable digital text."""
    doc = fitz.open(pdf_path)
    total_text = ""
    # Check up to the first 3 pages for selectable text
    for page in doc[:3]:
        total_text += page.get_text().strip()
    doc.close()
    return len(total_text) > 50


def convert_digital_pdf(pdf_path: str, docx_path: str):
    """Converts standard text-based PDFs directly to Word."""
    cv = Converter(pdf_path)
    cv.convert(docx_path, start=0, end=None)
    cv.close()


def convert_scanned_pdf_with_ai(pdf_path: str, docx_path: str):
    """Renders scanned PDF pages as images, extracts structure via Gemini, and builds a .docx."""
    pdf_doc = fitz.open(pdf_path)
    word_doc = Document()

    prompt = (
        "Extract all text from this document page accurately. "
        "Preserve the document structure using basic Markdown: "
        "use '# ' for main titles, '## ' for section headings, and '- ' for bullet points. "
        "Format tables cleanly as plain text rows separated by ' | '. "
        "Output ONLY the extracted content with no conversational intro or outro."
    )

    for page_num in range(len(pdf_doc)):
        page = pdf_doc[page_num]
        # Render page to high-res PNG bytes
        pix = page.get_pixmap(dpi=200)
        img_bytes = pix.tobytes("png")

        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=[
                types.Part.from_bytes(data=img_bytes, mime_type="image/png"),
                prompt,
            ],
        )

        extracted_text = response.text or ""

        # Parse basic Markdown structure into Word elements
        for line in extracted_text.splitlines():
            clean_line = line.strip()
            if not clean_line:
                continue
            if clean_line.startswith("# "):
                word_doc.add_heading(clean_line[2:], level=1)
            elif clean_line.startswith("## "):
                word_doc.add_heading(clean_line[3:], level=2)
            elif clean_line.startswith("### "):
                word_doc.add_heading(clean_line[4:], level=3)
            elif clean_line.startswith("- ") or clean_line.startswith("* "):
                word_doc.add_paragraph(clean_line[2:], style="List Bullet")
            else:
                word_doc.add_paragraph(clean_line)

        # Add a page break between pages (except after the last page)
        if page_num < len(pdf_doc) - 1:
            word_doc.add_page_break()

    pdf_doc.close()
    word_doc.save(docx_path)


def process_pdf_to_word(pdf_path: str, docx_path: str) -> str:
    """Routes the PDF to either fast conversion or AI OCR conversion."""
    if is_digital_pdf(pdf_path):
        convert_digital_pdf(pdf_path, docx_path)
        return "standard"
    else:
        convert_scanned_pdf_with_ai(pdf_path, docx_path)
        return "ai_ocr"
