import os
import re
import uuid
import traceback

from fastapi import APIRouter, UploadFile, File, HTTPException, BackgroundTasks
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
CANNOT = "This file could not be repaired. It may not be a PDF, or too much of it is missing."


def cleanup_files(*paths: str):
    for p in paths:
        try:
            if os.path.exists(p):
                os.remove(p)
        except Exception:
            pass


PAGE_RE = re.compile(rb"/Type\s*/Page(?![A-Za-z])")
OBJ_RE = re.compile(rb"(\d+)\s+(\d+)\s+obj\b")


def rebuild_page_tree(raw: bytes):
    """Last resort for a file whose end (catalog and page list) is missing, for example a cut-off download:
    find every page object that is still in the file and add a new page list and catalog behind them."""
    pages = []
    for m in PAGE_RE.finditer(raw):
        window = raw[max(0, m.start() - 2000):m.start()]
        cut = window.rfind(b"endobj")
        if cut != -1:
            window = window[cut + 6:]
        found = list(OBJ_RE.finditer(window))
        if found:
            num = int(found[-1].group(1))
            if num not in pages:
                pages.append(num)
    if not pages:
        return None
    top = max(int(x.group(1)) for x in OBJ_RE.finditer(raw))
    kids = " ".join(f"{n} 0 R" for n in pages)
    tail = (f"\n{top + 1} 0 obj\n<< /Type /Pages /Count {len(pages)} /Kids [{kids}] >>\nendobj\n"
            f"{top + 2} 0 obj\n<< /Type /Catalog /Pages {top + 1} 0 R >>\nendobj\n"
            f"trailer\n<< /Size {top + 3} /Root {top + 2} 0 R >>\n%%EOF\n").encode("latin-1")
    return raw + tail


def _try_open(data: bytes):
    try:
        doc = fitz.open(stream=data, filetype="pdf")
    except Exception:
        return None
    try:
        if doc.page_count > 0:
            return doc
    except Exception:
        pass
    doc.close()
    return None


def open_damaged(raw: bytes):
    """Open a PDF that may be damaged. Returns (document, how) where how is "normal" or "pages-rebuilt".
    MuPDF rebuilds a broken cross-reference table by itself; we also cut away junk in front of the
    %PDF header, and as a last resort build a new page list from the page objects that survive."""
    start = raw.find(b"%PDF-")
    clean = raw[start:] if start > 0 else raw
    doc = _try_open(clean) or (_try_open(raw) if clean is not raw else None)
    if doc is not None:
        return doc, "normal"
    patched = rebuild_page_tree(clean)
    if patched is not None:
        doc = _try_open(patched)
        if doc is not None:
            return doc, "pages-rebuilt"
    return None, ""


def page_is_readable(doc, page) -> bool:
    """A page counts as lost when its own object or the drawing instructions it points to are missing.
    (A page with no /Contents at all is simply blank, and is kept.)"""
    try:
        if doc.xref_object(page.xref).strip() in ("", "null"):
            return False
        kind, val = doc.xref_get_key(page.xref, "Contents")
        if kind == "xref":
            refs = [int(val.split()[0])]
        elif kind == "array":
            refs = [int(t) for t in re.findall(r"(\d+)\s+0\s+R", val)]
        else:
            refs = []
        if any(not doc.xref_is_stream(r) for r in refs):
            return False
        page.get_text("text")
        page.get_pixmap(dpi=24, alpha=False)         # forces the page's drawing instructions to be read
        return True
    except Exception:
        return False


@router.post("/repair-pdf")
def repair_pdf(background_tasks: BackgroundTasks, file: UploadFile = File(...)):
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported.")

    job_id = str(uuid.uuid4())
    base = os.path.splitext(os.path.basename(file.filename))[0] or "document"
    out_path = os.path.join(OUTPUT_DIR, f"{job_id}_repaired.pdf")
    doc = fresh = None

    try:
        raw = file.file.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES:
            raise HTTPException(status_code=413, detail="This PDF is larger than 50 MB.")
        if not raw.strip():
            raise HTTPException(status_code=400, detail="This file is empty.")

        doc, how = open_damaged(raw)
        if doc is None:
            raise HTTPException(status_code=400, detail=CANNOT)
        if doc.needs_pass:
            raise HTTPException(status_code=400, detail="This PDF is password protected. Unlock it first, then repair it.")

        total = doc.page_count
        was_repaired = bool(getattr(doc, "is_repaired", False)) or raw[:5] != b"%PDF-" or how != "normal"
        bad = [i for i in range(total) if not page_is_readable(doc, doc[i])]

        saved_whole = False
        if not bad:
            try:                                       # best case: keep everything, just write a clean new file
                doc.save(out_path, garbage=4, clean=True, deflate=True)
                saved_whole = True
            except Exception:
                saved_whole = False
        if not saved_whole:
            fresh = fitz.open()                        # otherwise rebuild page by page and leave out pages that cannot be read
            lost = list(bad)
            for i in range(total):
                if i in bad:
                    continue
                try:
                    fresh.insert_pdf(doc, from_page=i, to_page=i)
                except Exception:
                    lost.append(i)
            if fresh.page_count == 0:
                raise HTTPException(status_code=400, detail=CANNOT)
            fresh.save(out_path, garbage=4, clean=True, deflate=True)
            kept = fresh.page_count
            lost = sorted(set(lost))
            shown = ", ".join(str(n + 1) for n in lost[:12]) + (" and more" if len(lost) > 12 else "")
            if lost:
                note = f"Recovered {kept} of {total} pages. Pages that could not be recovered: {shown}."
            else:
                note = f"Repaired: the file was rebuilt and {total} page{'s' if total != 1 else ''} were recovered. Please check that every page looks right."
        else:
            note = (f"Repaired: the damaged structure was rebuilt and {total} page{'s' if total != 1 else ''} were recovered. Please check that every page looks right."
                    if was_repaired else
                    f"No damage was found in this file. It was cleaned and saved again ({total} page{'s' if total != 1 else ''}).")
        if how == "pages-rebuilt":
            note = f"The end of this file was missing (it may have been cut off). Recovered {fresh.page_count if fresh is not None else total} page{'s' if total != 1 else ''}; anything after the cut cannot be recovered."

        background_tasks.add_task(cleanup_files, out_path)
        return FileResponse(
            path=out_path,
            filename=f"{base}_repaired.pdf",
            media_type="application/pdf",
            headers={"X-Note": note, "X-Output-Count": "1"},
        )
    except HTTPException:
        cleanup_files(out_path)
        raise
    except Exception as e:
        traceback.print_exc()
        cleanup_files(out_path)
        raise HTTPException(status_code=500, detail=f"Could not repair the PDF ({type(e).__name__}). Please try again.")
    finally:
        for d in (fresh, doc):
            try:
                if d is not None:
                    d.close()
            except Exception:
                pass
