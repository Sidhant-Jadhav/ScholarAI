from rag.models import PageText
from rag.summarizer import page_chunks, summarize_pages


def test_page_range_keeps_pdf_page_metadata_and_scope():
    pages = [PageText("d", "book.pdf", "Reference Textbook", i, f"text {i}") for i in range(1, 5)]
    excerpts = page_chunks(pages, 2, 3)
    assert [item.chunk.page_number for item in excerpts] == [2, 3]
    result = summarize_pages(pages, 2, 3, None)
    assert "selected page excerpts" in result.text
    assert [item.chunk.page_number for item in result.sources] == [2, 3]


def test_page_range_is_limited_instead_of_silently_truncated():
    pages = [PageText("d", "book.pdf", "Reference Textbook", i, f"text {i}") for i in range(1, 22)]
    result = summarize_pages(pages, 1, 21, None)
    assert "limited to 20 pages" in result.text
