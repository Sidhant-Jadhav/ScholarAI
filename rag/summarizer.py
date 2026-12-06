"""Grounded topic and PDF page-range summaries."""
from __future__ import annotations

from rag.citations import validate_citations
from config import settings
from rag.llm import GroqProvider, LLMError
from rag.models import Answer, PageText, RetrievedChunk, TextChunk
from rag.vector_store import VectorStore


def page_chunks(pages: list[PageText], page_start: int, page_end: int) -> list[RetrievedChunk]:
    """Wrap page text as sourceable excerpts for a bounded range summary."""
    return [RetrievedChunk(TextChunk(f"{page.document_id}:p{page.page_number}:summary", page.document_id,
                                     page.document_name, page.role, page.page_number, page.text), 1.0)
            for page in pages if page_start <= page.page_number <= page_end]


def summarize_topic(topic: str, embedder, store: VectorStore, document_ids: set[str],
                    provider: GroqProvider | None, top_k: int = 5,
                    style: str = "Exam-oriented summary") -> Answer:
    query = embedder.encode([topic])[0]
    sources = [item for item in store.search(query, document_ids, top_k)
               if item.score >= settings.min_relevance_score]
    if not sources:
        return Answer("The selected documents do not contain enough evidence for this summary.")
    return _summarize(f"Summarize the topic: {topic}", sources, provider, style)


def summarize_pages(pages: list[PageText], start: int, end: int,
                    provider: GroqProvider | None,
                    style: str = "Exam-oriented summary") -> Answer:
    if start < 1 or end < start:
        raise ValueError("Enter a valid one-based PDF page range.")
    if end - start + 1 > 20:
        return Answer("Page-range summaries are limited to 20 pages per request. Select a smaller range to keep the prompt bounded.")
    sources = page_chunks(pages, start, end)
    if not sources:
        return Answer("No extractable text was found in the selected page range.")
    if provider is None:
        return Answer("Retrieval-only mode: selected page excerpts (not a generated summary).\n\n" +
                      "\n\n".join(f"[S{i}] Page {s.chunk.page_number}: {s.chunk.text}"
                                   for i, s in enumerate(sources, 1)), sources)
    return _summarize(f"Provide a {style.lower()} of PDF pages {start}-{end}.", sources, provider, style)


def _summarize(instruction: str, sources: list[RetrievedChunk], provider: GroqProvider | None,
               style: str = "Exam-oriented summary") -> Answer:
    if provider is None:
        return Answer("Retrieval-only mode: source excerpts are shown; no generated summary was produced.", sources)
    try:
        result = provider.complete(instruction, sources, style)
        valid, invalid = validate_citations(result.text, sources)
        warning = None if valid else f"Citation validation failed: {invalid or 'no source citation provided'}."
        return Answer(result.text, sources, mode="groq", citations_valid=valid, warning=warning,
                      details={"model": result.model, "prompt_tokens": result.prompt_tokens,
                               "completion_tokens": result.completion_tokens})
    except LLMError as exc:
        return Answer("Summary unavailable: " + str(exc), sources, mode="retrieval-only")
