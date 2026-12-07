import os
import re
import fitz  # PyMuPDF
from pdf2docx import Converter
from docx import Document
from google import genai
from google.genai import types

client = genai.Client()

def has_devanagari_or_broken_font(text: str) -> bool:
    """Checks if text contains Marathi/Hindi (Devanagari) or garbled legacy font characters."""
    if re.search(r"[\u0900-\u097F]", text):
        return True
    if "\ufffd" in text:
        return True
    return False

def is_clean_english_digital_pdf(pdf_path: str) -> bool:
    """Checks if the PDF is a clean English digital PDF suitable for fast conversion."""
    doc = fitz.open(pdf_path)
    total_text = ""
    for page in doc[:3]:
        total_text += page.get_text().strip()
    doc.close()

    if len(total_text) <= 50 or has_devanagari_or_broken_font(total_text):
        return False
    return True

def convert_digital_pdf(pdf_path: str, docx_path: str):
    """Converts standard English text-based PDFs directly to Word."""
    cv = Converter(pdf_path)
    cv.convert(docx_path, start=0, end=None)
    cv.close()

def convert_with_gemini_ai(pdf_path: str, docx_path: str):
    """Uses Gemini Vision AI for accurate English, Marathi, and Hindi OCR into .docx."""
    pdf_doc = fitz.open(pdf_path)
    word_doc = Document()

    prompt = (
        "Extract all text from this document page accurately in its original language "
        "(including Marathi, Hindi, or English). Fix any broken legacy font characters into clean Unicode text. "
        "Preserve the document structure using basic Markdown: "
        "use '# ' for main titles, '## ' for section headings, and '- ' for bullet points. "
        "Format tables cleanly as rows separated by ' | '. "
        "Output ONLY the extracted content with no extra commentary."
    )

    for page_num in range(len(pdf_doc)):
        page = pdf_doc[page_num]
        # Changed dpi=200 to dpi=150 to prevent Render memory crashes
        pix = page.get_pixmap(dpi=150)
        img_bytes = pix.tobytes("png")

         response = None
        for model_name in ["gemini-2.5-flash", "gemini-2.0-flash"]:
            try:
                response = client.models.generate_content(
                    model=model_name,
                    contents=[
                        types.Part.from_bytes(data=img_bytes, mime_type="image/png"),
                        prompt,
                    ],
                )
                if response and response.text:
                    break
            except Exception as model_err:
                print(f"Model {model_name} failed: {model_err}")

        if not response or not response.text:
            raise RuntimeError("AI extraction failed on both Gemini models.")


        extracted_text = response.text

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

        if page_num < len(pdf_doc) - 1:
            word_doc.add_page_break()

    pdf_doc.close()
    word_doc.save(docx_path)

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
