import pymupdf as fitz
import pytest

from rag.pdf_processor import PDFProcessingError, extract_pdf


def pdf_bytes(pages):
    doc = fitz.open()
    for text in pages:
        page = doc.new_page()
        page.insert_text((72, 72), text)
    value = doc.tobytes()
    doc.close()
    return value


def test_extract_text_and_pdf_page_metadata():
    pages = extract_pdf(pdf_bytes(["Page one networking", "Page two routing"]), "notes.pdf", "Lecture Notes")
    assert [page.page_number for page in pages] == [1, 2]
    assert {page.document_id for page in pages}.__len__() == 1
    assert pages[1].role == "Lecture Notes"
    assert "routing" in pages[1].text


@pytest.mark.parametrize("data", [b"", b"not a PDF"])
def test_empty_and_invalid_pdf_are_reported(data):
    with pytest.raises(PDFProcessingError):
        extract_pdf(data, "bad.pdf")


def test_no_text_scanned_pdf_message():
    doc = fitz.open()
    doc.new_page()
    data = doc.tobytes()
    doc.close()
    with pytest.raises(PDFProcessingError, match="scanned PDF"):
        extract_pdf(data, "scan.pdf")
