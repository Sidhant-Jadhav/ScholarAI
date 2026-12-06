from rag.models import RetrievedChunk, TextChunk
from utils.export import answers_to_markdown


def test_markdown_export_contains_question_answer_and_sources():
    source = RetrievedChunk(TextChunk("id", "d", "textbook.pdf", "Reference Textbook", 9, "Source text"), .8)
    result = answers_to_markdown([{"question_id": "M2-Q1", "marks": 5,
                                  "question": "Define a packet.", "answer": "A data unit.", "sources": [source]}])
    assert "M2-Q1" in result
    assert "A data unit" in result
    assert "PDF page 9" in result
