"""In-memory document text extraction for PDF, DOCX, and TXT uploads.

Uploaded files are processed purely in memory and never persisted to disk.
"""

from __future__ import annotations

import io
from pathlib import Path
from typing import Tuple

MAX_UPLOAD_BYTES = 5 * 1024 * 1024  # 5 MB
ALLOWED_EXTENSIONS = {".pdf", ".docx", ".txt"}


class DocumentExtractionError(ValueError):
    """Raised when an uploaded document cannot be validated or parsed."""


def extract_text_from_upload(filename: str, content: bytes) -> Tuple[str, str]:
    """Validate and extract text from an uploaded PDF, DOCX, or TXT file.

    Returns a tuple of (extracted_text, normalized_file_type).
    """
    if not filename:
        raise DocumentExtractionError("Uploaded file is missing a filename.")

    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise DocumentExtractionError(
            f"Unsupported file type '{ext or 'unknown'}'. Please upload a PDF, DOCX, or TXT file."
        )

    if not content:
        raise DocumentExtractionError("The uploaded file is empty.")

    if len(content) > MAX_UPLOAD_BYTES:
        raise DocumentExtractionError(
            "File is too large. Maximum supported size is 5 MB."
        )

    if ext == ".txt":
        text = _extract_txt(content)
        file_type = "TXT"
    elif ext == ".pdf":
        text = _extract_pdf(content)
        file_type = "PDF"
    else:
        text = _extract_docx(content)
        file_type = "DOCX"

    cleaned = "\n".join(line.strip() for line in text.splitlines() if line.strip()).strip()
    if not cleaned:
        raise DocumentExtractionError(
            f"No readable text was found inside this {file_type} document."
        )
    if len(cleaned) < 8:
        raise DocumentExtractionError(
            "The extracted text is too short to analyse. Please provide a more detailed brief."
        )

    return cleaned, file_type


def _extract_txt(content: bytes) -> str:
    for encoding in ("utf-8-sig", "utf-8", "latin-1"):
        try:
            return content.decode(encoding)
        except UnicodeDecodeError:
            continue
    raise DocumentExtractionError("Could not decode the TXT file as readable text.")


def _extract_pdf(content: bytes) -> str:
    try:
        from pypdf import PdfReader
    except ImportError as exc:
        raise DocumentExtractionError("PDF extraction library (pypdf) is not installed.") from exc

    try:
        reader = PdfReader(io.BytesIO(content))
        if reader.is_encrypted:
            raise DocumentExtractionError("Encrypted/password-protected PDFs are not supported.")
        pages = []
        for page in reader.pages:
            page_text = page.extract_text() or ""
            if page_text.strip():
                pages.append(page_text)
        return "\n\n".join(pages)
    except DocumentExtractionError:
        raise
    except Exception as exc:
        raise DocumentExtractionError(
            "The PDF file appears to be corrupted or unreadable."
        ) from exc


def _extract_docx(content: bytes) -> str:
    try:
        from docx import Document
    except ImportError as exc:
        raise DocumentExtractionError(
            "DOCX extraction library (python-docx) is not installed."
        ) from exc

    try:
        document = Document(io.BytesIO(content))
        blocks: list[str] = []
        for paragraph in document.paragraphs:
            if paragraph.text.strip():
                blocks.append(paragraph.text.strip())
        for table in document.tables:
            for row in table.rows:
                row_text = " | ".join(cell.text.strip() for cell in row.cells if cell.text.strip())
                if row_text:
                    blocks.append(row_text)
        return "\n".join(blocks)
    except Exception as exc:
        raise DocumentExtractionError(
            "The DOCX file appears to be corrupted or unreadable."
        ) from exc
