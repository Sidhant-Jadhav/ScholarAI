"""Incremental PDF text extraction with document and page provenance."""
from __future__ import annotations

import hashlib
from dataclasses import dataclass
from pathlib import Path
from typing import BinaryIO, Iterator

import pymupdf as fitz

from rag.models import PageText


class PDFProcessingError(ValueError):
    """Raised when a PDF cannot provide usable text."""


@dataclass(frozen=True)
class PDFInfo:
    document_id: str
    page_count: int


def pdf_buffer(source: bytes | bytearray | memoryview | BinaryIO) -> bytes | bytearray | memoryview:
    """Return a bytes-like view without copying Streamlit's in-memory upload."""
    if isinstance(source, (bytes, bytearray, memoryview)):
        return source
    getbuffer = getattr(source, "getbuffer", None)
    if getbuffer is not None:
        return getbuffer()
    current_position = None
    try:
        current_position = source.tell()
        source.seek(0)
    except (AttributeError, OSError):
        pass
    data = source.read()
    if current_position is not None:
        source.seek(current_position)
    return data


def stable_document_id(name: str, content: bytes | bytearray | memoryview) -> str:
    """Hash a PDF in small views so ID calculation does not duplicate its bytes."""
    digest = hashlib.sha256()
    view = memoryview(content)
    for offset in range(0, len(view), 1024 * 1024):
        digest.update(view[offset:offset + 1024 * 1024])
    return f"{Path(name).stem[:40]}-{digest.hexdigest()[:12]}"


def _open_pdf(source: bytes | bytearray | memoryview | BinaryIO, name: str):
    data = pdf_buffer(source)
    if not data:
        raise PDFProcessingError("The uploaded PDF is empty.")
    try:
        document = fitz.open(stream=data, filetype="pdf")
    except Exception as exc:
        raise PDFProcessingError("This file is not a readable PDF.") from exc
    if document.is_encrypted:
        document.close()
        raise PDFProcessingError("Password-protected PDFs are not supported.")
    if document.page_count == 0:
        document.close()
        raise PDFProcessingError("The PDF has no pages.")
    return document, data


def inspect_pdf(source: bytes | bytearray | memoryview | BinaryIO, name: str) -> PDFInfo:
    """Read only PDF metadata, suitable for showing page-range controls first."""
    document, data = _open_pdf(source, name)
    try:
        return PDFInfo(stable_document_id(name, data), document.page_count)
    finally:
        document.close()


def iter_pdf_pages(source: bytes | bytearray | memoryview | BinaryIO, name: str,
                   role: str = "Reference Textbook", max_pages: int = 2000,
                   page_start: int = 1, page_end: int | None = None) -> Iterator[PageText]:
    """Yield one selected page at a time; source page numbers remain one-based."""
    document, data = _open_pdf(source, name)
    try:
        if document.page_count > max_pages:
            raise PDFProcessingError(f"PDF has {document.page_count} pages; limit is {max_pages}.")
        end = document.page_count if page_end is None else page_end
        if page_start < 1 or end < page_start or end > document.page_count:
            raise PDFProcessingError(f"Select a page range from 1 to {document.page_count}.")
        document_id = stable_document_id(name, data)
        for page_index in range(page_start - 1, end):
            page = document.load_page(page_index)
            text = "\n".join(line.strip() for line in page.get_text("text").splitlines()).strip()
            yield PageText(document_id, name, role, page_index + 1, text)
    finally:
        document.close()


def extract_pdf(source: bytes | BinaryIO, name: str, role: str = "Reference Textbook",
                max_pages: int = 2000, page_start: int = 1,
                page_end: int | None = None) -> list[PageText]:
    """Compatibility wrapper for summary/tests that need a bounded list of pages."""
    pages = [page for page in iter_pdf_pages(source, name, role, max_pages, page_start, page_end) if page.text]
    if not pages:
        raise PDFProcessingError("No selectable text was found. This may be a scanned PDF; OCR is not included.")
    return pages
