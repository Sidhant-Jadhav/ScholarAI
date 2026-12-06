from rag.citations import validate_citations
from rag.models import RetrievedChunk, TextChunk


def sources():
    chunk = TextChunk("d:p1:c1", "d", "book.pdf", "Reference Textbook", 1, "A packet has a header.")
    return [RetrievedChunk(chunk, 0.7)]


def test_citation_ids_are_validated_against_retrieved_context():
    assert validate_citations("A packet has a header [S1].", sources()) == (True, [])
    valid, invalid = validate_citations("A packet has a header [S8].", sources())
    assert not valid and invalid == ["S8"]


def test_missing_citation_is_invalid():
    assert validate_citations("A packet has a header.", sources())[0] is False
