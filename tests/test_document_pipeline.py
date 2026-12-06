import numpy as np

from rag.pipeline import Pipeline
from rag.models import RetrievedChunk, TextChunk
from rag.text_chunker import TextChunker
from rag.vector_store import VectorStore
from tests.helpers import make_pdf


class Tokenizer:
    def encode(self, text, add_special_tokens=False):
        return text.split()

    def decode(self, token_ids, skip_special_tokens=True):
        return " ".join(token_ids)


class FakeEmbedder:
    dimension = 3
    model = type("Model", (), {"tokenizer": Tokenizer()})()

    def __init__(self):
        self.batch_sizes = []

    def encode(self, texts, batch_size=32):
        self.batch_sizes.append(len(texts))
        vectors = []
        for text in texts:
            low = text.lower()
            if "packet" in low or "header" in low:
                vectors.append([1.0, 0, 0])
            elif "routing" in low:
                vectors.append([0, 1.0, 0])
            else:
                vectors.append([0, 0, 1.0])
        return np.asarray(vectors, dtype=np.float32)


def test_multiple_documents_role_filtering_and_removal():
    embedder = FakeEmbedder()
    pipeline = Pipeline(embedder, VectorStore(3), chunker=TextChunker(Tokenizer(), 30, 3))
    book = pipeline.ingest("book.pdf", make_pdf("A packet contains a header and payload."), "Reference Textbook")
    bank = pipeline.ingest("bank.pdf", make_pdf("Question 1 explain packet headers."), "Question Bank")
    assert len(pipeline.documents) == 2
    # The retrieval call receives only explicitly selected reference IDs.
    result, _ = pipeline.answer("What does a packet include?", {book.document_id}, None, top_k=4)
    assert result.sources
    assert all(source.chunk.document_id == book.document_id for source in result.sources)
    assert all(source.chunk.document_id != bank.document_id for source in result.sources)
    pipeline.set_role(bank.document_id, "Lecture Notes")
    assert pipeline.documents[bank.document_id].chunks[0].role == "Lecture Notes"
    pipeline.remove(bank.document_id)
    assert pipeline.store.vector_count == len(book.chunks)


def test_low_relevance_question_is_reported_as_unsupported(monkeypatch):
    from dataclasses import replace
    import rag.pipeline as pipeline_module
    monkeypatch.setattr(pipeline_module, "settings", replace(pipeline_module.settings, min_relevance_score=0.30))
    pipeline = Pipeline(FakeEmbedder(), VectorStore(3), chunker=TextChunker(Tokenizer(), 30, 3))
    book = pipeline.ingest("book.pdf", make_pdf("A packet contains a header."), "Reference Textbook")
    unsupported = RetrievedChunk(TextChunk("low", book.document_id, book.name, book.role, 1, "Unrelated page"), .095)
    monkeypatch.setattr(pipeline.store, "search", lambda *args, **kwargs: [unsupported])
    answer, diagnostics = pipeline.answer("What is the capital of Mars?", {book.document_id}, None)
    assert not answer.sources
    assert "not contain enough evidence" in answer.text
    assert diagnostics["raw_retrieved"][0].score == .095


def test_incremental_page_range_batches_progress_and_duplicate_cache(monkeypatch):
    from dataclasses import replace
    import rag.pipeline as pipeline_module
    monkeypatch.setattr(pipeline_module, "settings", replace(pipeline_module.settings,
        embedding_chunks_batch=2, embedding_encode_batch=1))
    embedder = FakeEmbedder()
    pipeline = Pipeline(embedder, VectorStore(3), chunker=TextChunker(Tokenizer(), 30, 3))
    events = []
    content = make_pdf("first page", "second page", "third page", "fourth page")
    record = pipeline.ingest("book.pdf", content, "Reference Textbook", page_start=2, page_end=4,
                            progress_callback=events.append)
    assert record.page_count == 4
    assert [page.page_number for page in record.pages] == [2, 3, 4]
    assert len(record.chunks) == 3
    assert max(embedder.batch_sizes) <= 2
    assert events[-1]["pages_processed"] == events[-1]["total_pages"] == 3
    assert events[-1]["chunks_generated"] == events[-1]["embeddings_created"] == 3
    before = list(embedder.batch_sizes)
    duplicate = pipeline.ingest("book.pdf", content, "Reference Textbook", page_start=2, page_end=4)
    assert duplicate is record
    assert embedder.batch_sizes == before


def test_930_page_document_processes_incrementally():
    embedder = FakeEmbedder()
    pipeline = Pipeline(embedder, VectorStore(3), chunker=TextChunker(Tokenizer(), 30, 3))
    # Synthetic, text-based fixture exercises the full large-page path without downloading a model.
    content = make_pdf(*[f"Page {page} contains academic text." for page in range(1, 931)])
    record = pipeline.ingest("synthetic-textbook.pdf", content, "Reference Textbook")
    assert record.page_count == len(record.pages) == 930
    assert record.pages[0].page_number == 1 and record.pages[-1].page_number == 930
    assert len(record.chunks) == pipeline.store.vector_count == 930
    assert max(embedder.batch_sizes) <= 128


def test_independent_sessions_do_not_share_documents_indexes_or_answers():
    user_a = Pipeline(FakeEmbedder(), VectorStore(3), chunker=TextChunker(Tokenizer(), 30, 3))
    user_b = Pipeline(FakeEmbedder(), VectorStore(3), chunker=TextChunker(Tokenizer(), 30, 3))
    a = user_a.ingest("a.pdf", make_pdf("User A private astronomy passage."), "Reference Textbook")
    b = user_b.ingest("b.pdf", make_pdf("User B private chemistry passage."), "Reference Textbook")
    session_a = {"chat": [{"role": "user", "content": "A question"}], "question_answers": {"a": {"Q1": "A"}}}
    session_b = {"chat": [], "question_answers": {"b": {}}}

    assert set(user_a.documents) == {a.document_id}
    assert set(user_b.documents) == {b.document_id}
    assert user_a.store.vector_count == user_b.store.vector_count == 1
    answer_a, _ = user_a.answer("astronomy", {a.document_id}, None)
    answer_b, _ = user_b.answer("chemistry", {b.document_id}, None)
    assert all(source.chunk.document_id == a.document_id for source in answer_a.sources)
    assert all(source.chunk.document_id == b.document_id for source in answer_b.sources)
    user_a.remove(a.document_id)
    assert not user_a.documents and user_a.store.vector_count == 0
    assert b.document_id in user_b.documents and user_b.store.vector_count == 1
    assert session_a["chat"] and not session_b["chat"]
    assert session_a["question_answers"] != session_b["question_answers"]


def test_session_resource_caps_are_enforced(monkeypatch):
    from dataclasses import replace
    import rag.pipeline as pipeline_module
    monkeypatch.setattr(pipeline_module, "settings", replace(pipeline_module.settings,
        local_max_documents=1, local_max_session_mb=100, local_max_session_pages=10))
    pipeline = Pipeline(FakeEmbedder(), VectorStore(3), chunker=TextChunker(Tokenizer(), 30, 3))
    pipeline.ingest("one.pdf", make_pdf("First academic page."), "Reference Textbook")
    import pytest
    from rag.pdf_processor import PDFProcessingError
    with pytest.raises(PDFProcessingError, match="document limit"):
        pipeline.ingest("two.pdf", make_pdf("Second academic page."), "Question Bank")
