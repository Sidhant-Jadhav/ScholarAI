"""Small, transparent retrieval evaluation metrics."""
from __future__ import annotations


def hit_at_k(retrieved_document_ids: list[str], relevant_document_ids: set[str], k: int) -> float:
    """Return 1 if any relevant document appears in the top k, otherwise 0."""
    return float(any(doc_id in relevant_document_ids for doc_id in retrieved_document_ids[:k]))
