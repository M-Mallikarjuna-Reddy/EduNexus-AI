"""Text, PDF, and image OCR with bounded uploads and source page preservation."""
import io, subprocess, tempfile
from pathlib import Path
from PIL import Image
from pypdf import PdfReader
from .engine import chunk_pages
MAX_BYTES=10*1024*1024
def parse(name,data):
    if not data or len(data)>MAX_BYTES:raise ValueError("Upload a non-empty file no larger than 10 MB.")
    ext=Path(name).suffix.lower()
    if ext in (".txt",".md"):
        try:pages=data.decode("utf-8").split("\f")
        except UnicodeDecodeError:raise ValueError("Text uploads must be UTF-8.")
    elif ext==".pdf":
        try:
            reader=PdfReader(io.BytesIO(data))
            if reader.is_encrypted:raise ValueError("Encrypted PDFs are not supported.")
            if len(reader.pages)>100:raise ValueError("PDF limit is 100 pages.")
            pages=[p.extract_text() or "" for p in reader.pages]
        except ValueError:raise
        except Exception:raise ValueError("Invalid or unreadable PDF.")
    elif ext in (".png",".jpg",".jpeg",".webp"):
        try:
            img=Image.open(io.BytesIO(data))
            if img.width*img.height>20_000_000:raise ValueError("Image is too large.")
            img.load()
            with tempfile.TemporaryDirectory() as temp:
                f=Path(temp)/"source.png";img.convert("RGB").save(f)
                p=subprocess.run(["tesseract",str(f),"stdout","-l","eng"],capture_output=True,text=True,timeout=30,check=True)
                pages=[p.stdout]
        except FileNotFoundError:raise ValueError("Image OCR requires Tesseract.")
        except ValueError:raise
        except Exception:raise ValueError("Invalid image or OCR failed.")
    else:raise ValueError("Supported formats: PDF, TXT, MD, PNG, JPG, WEBP.")
    if sum(map(len,pages))>1_000_000:raise ValueError("Extracted text exceeds the 1 MB limit.")
    passages=chunk_pages(name,pages)
    if not passages:raise ValueError("No usable text found. Upload a text-based document or a readable image.")
    return passages
