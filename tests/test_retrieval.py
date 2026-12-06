import numpy as np
import pytest

from rag.models import TextChunk
from rag.vector_store import VectorStore


def chunk(doc, text, role="Reference Textbook"):
    return TextChunk(f"{doc}:1", doc, f"{doc}.pdf", role, 1, text, 3)


def test_faiss_cosine_search_and_document_filter():
    store = VectorStore(2)
    store.add_document([chunk("a", "routing")], np.array([[1, 0]], dtype=np.float32))
    store.add_document([chunk("b", "unrelated")], np.array([[0, 1]], dtype=np.float32))
    found = store.search(np.array([0.9, 0.1]), {"a"}, top_k=3)
    assert len(found) == 1
    assert found[0].chunk.document_id == "a"
    assert found[0].score > 0.9


def test_vector_shape_and_dimension_are_checked():
    store = VectorStore(2)
    with pytest.raises(ValueError):
        store.add_document([chunk("a", "x")], np.ones((1, 3), dtype=np.float32))
    with pytest.raises(ValueError):
        store.search(np.ones(3), {"a"})


def test_document_removal_clears_vectors():
    store = VectorStore(2)
    store.add_document([chunk("a", "routing")], np.array([[1, 0]], dtype=np.float32))
    store.remove_document("a")
    assert store.vector_count == 0
    assert store.search(np.array([1, 0]), {"a"}) == []
