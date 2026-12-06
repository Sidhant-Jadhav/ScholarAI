"""Orchestrates bounded PDF ingestion and question answering."""
from __future__ import annotations

import time
import threading
from datetime import datetime
from dataclasses import dataclass, field
from typing import Callable

import numpy as np

from config import settings
from rag.embeddings import Embedder
from rag.llm import GroqProvider, grounded_answer
from rag.models import Answer, PageText, TextChunk
from rag.pdf_processor import PDFProcessingError, inspect_pdf, iter_pdf_pages, pdf_buffer
from rag.text_chunker import TextChunker
from rag.vector_store import VectorStore

ProgressCallback = Callable[[dict], None]
_ingest_lock = threading.Lock()


@dataclass
class DocumentRecord:
    document_id: str
    name: str
    role: str
    size_bytes: int
    pages: list[PageText]
    chunks: list[TextChunk]
    page_count: int = 0
    page_start: int = 1
    page_end: int = 0
    created_at: str = ""


@dataclass
class Pipeline:
    """A session-owned collection of extracted documents and vector indexes."""
    embedder: Embedder
    store: VectorStore
    documents: dict[str, DocumentRecord] = field(default_factory=dict)
    chunker: TextChunker | None = None
    embedding_model: str = settings.embedding_model

    @classmethod
    def create(cls, embedding_model: str = settings.embedding_model,
               chunk_tokens: int = settings.chunk_tokens,
               chunk_overlap: int = settings.chunk_overlap) -> "Pipeline":
        embedder = Embedder(embedding_model)
        tokenizer = embedder.model.tokenizer
        pipeline = cls(embedder, VectorStore(embedder.dimension),
                       chunker=TextChunker(tokenizer, chunk_tokens, chunk_overlap),
                       embedding_model=embedding_model)
        return pipeline

    def ingest(self, name: str, content, role: str, max_pages: int = settings.max_pdf_pages,
               page_start: int = 1, page_end: int | None = None,
               progress_callback: ProgressCallback | None = None) -> DocumentRecord:
        if not _ingest_lock.acquire(blocking=False):
            raise PDFProcessingError("Another document is being indexed on this server. Wait for it to finish, then retry.")
        try:
            return self._ingest(name, content, role, max_pages, page_start, page_end, progress_callback)
        finally:
            _ingest_lock.release()

    def _ingest(self, name: str, content, role: str, max_pages: int,
                page_start: int, page_end: int | None,
                progress_callback: ProgressCallback | None) -> DocumentRecord:
        """Extract one page at a time and add embeddings in bounded batches."""
        data = pdf_buffer(content)
        if len(data) > settings.max_upload_mb * 1024 * 1024:
            raise PDFProcessingError(f"PDF is larger than the {settings.max_upload_mb} MB limit for this deployment.")
        info = inspect_pdf(data, name)
        if info.page_count > max_pages:
            raise PDFProcessingError(f"PDF has {info.page_count} pages; limit is {max_pages}.")
        end = info.page_count if page_end is None else page_end
        if page_start < 1 or end < page_start or end > info.page_count:
            raise PDFProcessingError(f"Select a page range from 1 to {info.page_count}.")
        document_id = info.document_id if page_start == 1 and end == info.page_count else f"{info.document_id}-p{page_start}-{end}"
        if document_id in self.documents:
            existing = self.documents[document_id]
            if existing.role != role:
                self.set_role(document_id, role)
            return existing

        selected_count = end - page_start + 1
        if len(self.documents) >= settings.max_documents:
            raise PDFProcessingError(f"This session has reached its {settings.max_documents}-document limit. Remove a document before adding another.")
        current_bytes = sum(item.size_bytes for item in self.documents.values())
        if current_bytes + len(data) > settings.max_session_bytes:
            limit_mb = settings.max_session_bytes // (1024 * 1024)
            raise PDFProcessingError(f"This session would exceed its {limit_mb} MB total document limit. Remove a document or use a smaller page range/file.")
        current_pages = sum(item.page_end - item.page_start + 1 for item in self.documents.values())
        if current_pages + selected_count > settings.max_session_pages:
            raise PDFProcessingError(f"This session would exceed its {settings.max_session_pages:,}-page total limit. Remove a document or select a smaller range.")

        pages: list[PageText] = []
        chunks: list[TextChunk] = []
        pending: list[TextChunk] = []
        pages_processed = chunks_generated = embeddings_created = 0
        emit_every = max(1, selected_count // 100)
        self.store.begin_document(document_id)

        def emit(stage: str, current_page: int | None = None) -> None:
            if progress_callback:
                progress_callback({"stage": stage, "pages_processed": pages_processed,
                                   "total_pages": selected_count, "chunks_generated": chunks_generated,
                                   "embeddings_created": embeddings_created, "current_page": current_page})

        def index_batch() -> None:
            nonlocal embeddings_created
            if not pending:
                return
            _, encode_batch = settings.embedding_batch_limits
            vectors = self.embedder.encode([item.text for item in pending], batch_size=encode_batch)
            self.store.add_document_batch(document_id, pending, vectors)
            embeddings_created += len(pending)
            pending.clear()
            emit("Embedding")

        try:
            for page in iter_pdf_pages(data, name, role, max_pages, page_start, end):
                # Keep original PDF page numbering and the scoped index ID in citations.
                page.document_id = document_id
                pages_processed += 1
                if page.text:
                    pages.append(page)
                    new_chunks = self.chunker.split_pages([page]) if self.chunker else []
                    chunks.extend(new_chunks)
                    pending.extend(new_chunks)
                    chunks_generated += len(new_chunks)
                    chunks_batch, encode_batch = settings.embedding_batch_limits
                    while len(pending) >= chunks_batch:
                        batch = pending[:chunks_batch]
                        del pending[:chunks_batch]
                        vectors = self.embedder.encode([item.text for item in batch], batch_size=encode_batch)
                        self.store.add_document_batch(document_id, batch, vectors)
                        embeddings_created += len(batch)
                        emit("Embedding", page.page_number)
                if pages_processed % emit_every == 0 or pages_processed == selected_count:
                    emit("Extracting", page.page_number)
            index_batch()
            if not chunks:
                raise PDFProcessingError("No selectable text was found. This may be a scanned PDF; OCR is not included.")
            record = DocumentRecord(document_id, name, role, len(data), pages, chunks,
                                    info.page_count, page_start, end,
                                    datetime.now().astimezone().isoformat(timespec="seconds"))
            self.documents[document_id] = record
            emit("Complete", end)
            return record
        except (MemoryError, RuntimeError) as exc:
            self.store.remove_document(document_id)
            if isinstance(exc, MemoryError) or "out of memory" in str(exc).lower():
                raise PDFProcessingError("The document exceeded available memory during indexing. Close other applications or select a smaller page range, then retry.") from exc
            raise
        except Exception:
            self.documents.pop(document_id, None)
            self.store.remove_document(document_id)
            raise

    def remove(self, document_id: str) -> None:
        self.documents.pop(document_id, None)
        self.store.remove_document(document_id)

    def set_role(self, document_id: str, role: str) -> None:
        record = self.documents[document_id]
        record.role = role
        for page in record.pages:
            page.role = role
        for chunk in record.chunks:
            chunk.role = role

    def answer(self, question: str, reference_ids: set[str], provider: GroqProvider | None,
               style: str = "Detailed explanation", history: list[dict[str, str]] | None = None,
               top_k: int = settings.top_k) -> tuple[Answer, dict]:
        started = time.perf_counter()
        query_vector = self.embedder.encode([question])[0]
        raw_retrieved = self.store.search(query_vector, reference_ids, min(top_k, settings.max_top_k))
        retrieved = [item for item in raw_retrieved if item.score >= settings.min_relevance_score]
        answer = grounded_answer(question, retrieved, provider, style, history)
        diagnostics = {"elapsed_seconds": time.perf_counter() - started,
                      "query_dimension": len(query_vector), "retrieved": retrieved,
                      "raw_retrieved": raw_retrieved,
                      "minimum_relevance_score": settings.min_relevance_score,
                      "indexed_vectors": self.store.vector_count}
        return answer, diagnostics
