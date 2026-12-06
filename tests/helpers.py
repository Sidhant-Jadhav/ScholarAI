"""Shared small synthetic-PDF helper for tests."""
import pymupdf as fitz


def make_pdf(*page_texts):
    document = fitz.open()
    for text in page_texts:
        page = document.new_page()
        page.insert_text((72, 72), text)
    data = document.tobytes()
    document.close()
    return data
