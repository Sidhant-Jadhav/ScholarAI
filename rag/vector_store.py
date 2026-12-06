"""FAISS indexes kept per document so retrieval can be filtered before search."""
from __future__ import annotations

import faiss
import numpy as np

from rag.models import RetrievedChunk, TextChunk


class VectorStore:
    """Keep normalized vectors and metadata in memory for one Streamlit session."""

    def __init__(self, dimension: int):
        self.dimension = dimension
        self._indexes: dict[str, faiss.IndexFlatIP] = {}
        self._chunks: dict[str, list[TextChunk]] = {}

    @property
    def vector_count(self) -> int:
        return sum(index.ntotal for index in self._indexes.values())

    def add_document(self, chunks: list[TextChunk], vectors: np.ndarray) -> None:
        if not chunks:
            return
        doc_id = chunks[0].document_id
        self.begin_document(doc_id)
        self.add_document_batch(doc_id, chunks, vectors)

    def begin_document(self, document_id: str) -> None:
        """Start a new incremental FAISS index for a document."""
        self.remove_document(document_id)
        self._indexes[document_id] = faiss.IndexFlatIP(self.dimension)
        self._chunks[document_id] = []

    def restore_document(self, document_id: str, index, chunks: list[TextChunk]) -> None:
        """Attach a validated app-owned FAISS index and its matching metadata."""
        if index.d != self.dimension or index.ntotal != len(chunks):
            raise ValueError("Restored index dimensions or vector count do not match metadata.")
        if any(chunk.document_id != document_id for chunk in chunks):
            raise ValueError("Restored chunks do not belong to this document.")
        self._indexes[document_id] = index
        self._chunks[document_id] = list(chunks)

    def add_document_batch(self, document_id: str, chunks: list[TextChunk], vectors: np.ndarray) -> None:
        """Normalize and append one bounded embedding batch to its document index."""
        if not chunks:
            return
        if vectors.shape != (len(chunks), self.dimension):
            raise ValueError("Embedding shape does not match chunks and index dimension.")
        if any(c.document_id != document_id for c in chunks):
            raise ValueError("Add one document per index operation.")
        if document_id not in self._indexes:
            self.begin_document(document_id)
        normalized = np.ascontiguousarray(vectors, dtype=np.float32)
        faiss.normalize_L2(normalized)
        self._indexes[document_id].add(normalized)
        self._chunks[document_id].extend(chunks)

    def remove_document(self, document_id: str) -> None:
        self._indexes.pop(document_id, None)
        self._chunks.pop(document_id, None)

    def search(self, query_vector: np.ndarray, document_ids: set[str] | None = None,
               top_k: int = 5) -> list[RetrievedChunk]:
        if top_k < 1:
            return []
        query = np.asarray(query_vector, dtype=np.float32).reshape(1, -1).copy()
        if query.shape[1] != self.dimension:
            raise ValueError("Query embedding dimension does not match the vector index.")
        faiss.normalize_L2(query)
        results: list[RetrievedChunk] = []
        selected = document_ids if document_ids is not None else set(self._indexes)
        for doc_id in selected:
            index = self._indexes.get(doc_id)
            if index is None or index.ntotal == 0:
                continue
            scores, indices = index.search(query, min(top_k, index.ntotal))
            for score, item_index in zip(scores[0], indices[0]):
                if item_index >= 0:
                    results.append(RetrievedChunk(self._chunks[doc_id][int(item_index)], float(score)))
        return sorted(results, key=lambda item: item.score, reverse=True)[:top_k]
