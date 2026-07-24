"""File Service — parse PDF, DOCX, MD, TXT and handle image uploads."""

import base64
import logging
import os
import re
import tempfile
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)


def parse_file(file_path: str) -> dict[str, Any]:
    """Parse a file and return its content + metadata."""
    path = Path(file_path)
    if not path.exists():
        return {"error": f"File not found: {file_path}", "type": "error"}

    ext = path.suffix.lower()
    filename = path.name
    size = path.stat().st_size

    if ext in (".png", ".jpg", ".jpeg", ".gif", ".webp"):
        return _parse_image(path, filename)
    elif ext == ".pdf":
        return _parse_pdf(path, filename)
    elif ext == ".docx":
        return _parse_docx(path, filename)
    elif ext in (".md", ".txt", ".py", ".js", ".ts", ".vue", ".json", ".yaml", ".yml", ".csv", ".xml", ".html", ".css"):
        return _parse_text(path, filename)
    else:
        return {"error": f"Unsupported file type: {ext}", "type": "error"}


def get_file_content_text(file_path: str) -> str | None:
    """Extract text content from a file. Returns None if it's an image."""
    result = parse_file(file_path)
    if result.get("type") == "image":
        return None
    return result.get("content", "")


def get_image_base64(file_path: str) -> str | None:
    """Get base64 encoded image data. Returns None if not an image."""
    result = parse_file(file_path)
    if result.get("type") == "image":
        return result.get("base64")
    return None


def _parse_image(path: Path, filename: str) -> dict[str, Any]:
    """Parse an image file — return base64 for vision models."""
    with open(path, "rb") as f:
        data = f.read()
    ext = path.suffix.lower().replace(".", "")
    mime = f"image/{'jpeg' if ext == 'jpg' else ext}"
    b64 = base64.b64encode(data).decode("utf-8")

    return {
        "type": "image",
        "filename": filename,
        "size": len(data),
        "mime": mime,
        "base64": b64,
        "data_url": f"data:{mime};base64,{b64}",
        "content": f"[Image: {filename} ({len(data)} bytes)]",
    }


def _parse_pdf(path: Path, filename: str) -> dict[str, Any]:
    """Parse PDF file — extract text using PyMuPDF."""
    try:
        import fitz  # PyMuPDF
    except ImportError:
        return {
            "type": "text",
            "filename": filename,
            "content": "[PDF parsing requires PyMuPDF: pip install pymupdf]",
            "size": path.stat().st_size,
        }

    try:
        doc = fitz.open(str(path))
        pages = []
        for page_num in range(min(len(doc), 50)):  # Max 50 pages
            page = doc[page_num]
            text = page.get_text()
            if text.strip():
                pages.append(f"--- Page {page_num + 1} ---\n{text.strip()}")
        doc.close()
        content = "\n\n".join(pages) if pages else "[No extractable text found in PDF]"
        return {
            "type": "text",
            "filename": filename,
            "content": content[:100000],  # Cap at 100K chars
            "size": path.stat().st_size,
            "pages": len(doc) if doc else 0,
        }
    except Exception as e:
        logger.warning("PDF parse failed: %s", e)
        return {"type": "text", "filename": filename, "content": f"[PDF parse error: {e}]", "size": path.stat().st_size}


def _parse_docx(path: Path, filename: str) -> dict[str, Any]:
    """Parse DOCX file."""
    try:
        from docx import Document
    except ImportError:
        return {
            "type": "text",
            "filename": filename,
            "content": "[DOCX parsing requires python-docx: pip install python-docx]",
            "size": path.stat().st_size,
        }

    try:
        doc = Document(str(path))
        paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
        content = "\n".join(paragraphs) if paragraphs else "[No text found in DOCX]"
        return {
            "type": "text",
            "filename": filename,
            "content": content[:100000],
            "size": path.stat().st_size,
        }
    except Exception as e:
        logger.warning("DOCX parse failed: %s", e)
        return {"type": "text", "filename": filename, "content": f"[DOCX parse error: {e}]", "size": path.stat().st_size}


def _parse_text(path: Path, filename: str) -> dict[str, Any]:
    """Parse plain text file."""
    try:
        content = path.read_text(encoding="utf-8", errors="replace")
        return {
            "type": "text",
            "filename": filename,
            "content": content[:100000],
            "size": len(content),
        }
    except Exception as e:
        return {"type": "text", "filename": filename, "content": f"[Read error: {e}]", "size": 0}


def save_upload(upload_data: bytes, filename: str, upload_dir: str | None = None) -> str:
    """Save an uploaded file to disk. Returns the file path."""
    if upload_dir is None:
        upload_dir = tempfile.gettempdir()
    os.makedirs(upload_dir, exist_ok=True)
    safe_name = re.sub(r"[^\w\-.]", "_", filename)
    file_path = os.path.join(upload_dir, safe_name)
    with open(file_path, "wb") as f:
        f.write(upload_data)
    return file_path
