"""
office2pdf.py - Convert PowerPoint, Excel, Word and image files to PDF.

Requirements:
    pip install Pillow
    LibreOffice installed (the `soffice` command) for PowerPoint/Excel.

Usage (Python):
    from office2pdf import convert_to_pdf
    convert_to_pdf("slides.pptx")                  # -> slides.pdf
    convert_to_pdf("data.xlsx", "out/data.pdf")
    convert_to_pdf("photo.jpg")

Usage (CLI):
    python office2pdf.py file1.pptx file2.xlsx photo.png [-o OUTPUT_DIR]
"""

import argparse
import shutil
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageSequence

OFFICE_EXTS = {
    ".ppt", ".pptx", ".pps", ".ppsx", ".odp",   # PowerPoint
    ".xls", ".xlsx", ".xlsm", ".ods", ".csv",   # Excel
    ".doc", ".docx", ".odt", ".rtf",            # Word
}
IMAGE_EXTS = {
    ".jpg", ".jpeg", ".png", ".bmp", ".gif",
    ".tif", ".tiff", ".webp",
}


def _find_soffice() -> str:
    for name in ("soffice", "libreoffice"):
        path = shutil.which(name)
        if path:
            return path
    # Common install locations (Windows / macOS)
    for p in (
        r"C:\Program Files\LibreOffice\program\soffice.exe",
        r"C:\Program Files (x86)\LibreOffice\program\soffice.exe",
        "/Applications/LibreOffice.app/Contents/MacOS/soffice",
    ):
        if Path(p).exists():
            return p
    raise RuntimeError("LibreOffice not found. Install it to convert PPT/Excel files.")


def _office_to_pdf(src: Path, dst: Path, timeout: int = 180) -> None:
    soffice = _find_soffice()
    with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as profile:
        cmd = [
            soffice,
            f"-env:UserInstallation=file://{Path(profile).as_posix()}",  # avoids profile lock issues
            "--headless",
            "--convert-to", "pdf",
            "--outdir", tmp,
            str(src),
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        out = Path(tmp) / (src.stem + ".pdf")
        if result.returncode != 0 or not out.exists():
            raise RuntimeError(f"LibreOffice conversion failed: {result.stderr or result.stdout}")
        shutil.move(str(out), str(dst))


def _image_to_pdf(src: Path, dst: Path) -> None:
    with Image.open(src) as img:
        frames = []
        for frame in ImageSequence.Iterator(img):  # handles multi-page TIFF / GIF
            f = frame.copy()
            if f.mode in ("RGBA", "LA", "P"):
                f = f.convert("RGBA")
                bg = Image.new("RGB", f.size, (255, 255, 255))
                bg.paste(f, mask=f.split()[-1])
                f = bg
            elif f.mode != "RGB":
                f = f.convert("RGB")
            frames.append(f)
    if not frames:
        raise RuntimeError(f"No image data in {src}")
    frames[0].save(dst, "PDF", resolution=100.0, save_all=True, append_images=frames[1:])


def convert_to_pdf(input_path, output_path=None) -> Path:
    """Convert a PowerPoint, Excel or image file to PDF. Returns the PDF path."""
    src = Path(input_path)
    if not src.is_file():
        raise FileNotFoundError(src)

    dst = Path(output_path) if output_path else src.with_suffix(".pdf")
    dst.parent.mkdir(parents=True, exist_ok=True)

    ext = src.suffix.lower()
    if ext in OFFICE_EXTS:
        _office_to_pdf(src, dst)
    elif ext in IMAGE_EXTS:
        _image_to_pdf(src, dst)
    else:
        raise ValueError(f"Unsupported file type: {ext}")
    return dst


def main():
    ap = argparse.ArgumentParser(description="Convert PowerPoint/Excel/images to PDF")
    ap.add_argument("files", nargs="+")
    ap.add_argument("-o", "--outdir", help="Output directory (default: next to each input)")
    args = ap.parse_args()

    for f in args.files:
        out = Path(args.outdir) / (Path(f).stem + ".pdf") if args.outdir else None
        try:
            print(f"OK   {f} -> {convert_to_pdf(f, out)}")
        except Exception as e:
            print(f"FAIL {f}: {e}")


if __name__ == "__main__":
    main()
