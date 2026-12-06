from rag.models import PageText
from rag.text_chunker import TextChunker


class WordTokenizer:
    def encode(self, text, add_special_tokens=False):
        return text.split()

    def decode(self, tokens, skip_special_tokens=True):
        return " ".join(tokens)


def test_chunks_have_configured_size_and_overlap():
    page = PageText("d", "x.pdf", "Reference Textbook", 3, "one two three four five six seven")
    chunks = TextChunker(WordTokenizer(), chunk_tokens=4, overlap=2).split_pages([page])
    assert [chunk.token_count for chunk in chunks] == [4, 4, 3]
    assert chunks[0].text.split()[-2:] == chunks[1].text.split()[:2]
    assert all(chunk.page_number == 3 for chunk in chunks)


def test_chunker_validates_overlap():
    try:
        TextChunker(WordTokenizer(), 5, 5)
    except ValueError:
        pass
    else:
        raise AssertionError("overlap equal to chunk size must be rejected")
