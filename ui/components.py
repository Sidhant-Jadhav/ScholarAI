"""Small reusable presentation helpers for ScholarAI pages."""
from __future__ import annotations

from pathlib import Path
import base64

import streamlit as st

from rag.models import RetrievedChunk

ROOT = Path(__file__).resolve().parents[1]


def brand() -> None:
    icon = base64.b64encode((ROOT / "assets" / "scholarai.svg").read_bytes()).decode("ascii")
    st.sidebar.markdown(
        f'<div class="brand-row"><img src="data:image/svg+xml;base64,{icon}" alt="ScholarAI logo">'
        '<div><div class="brand-name">ScholarAI</div><div class="brand-tagline">Your intelligent study companion.</div></div></div>',
        unsafe_allow_html=True)


def page_heading(title: str, description: str, section: str = "WORKSPACE") -> None:
    st.markdown(f'<div class="page-kicker">{section}</div>', unsafe_allow_html=True)
    st.title(title)
    st.markdown(f'<div class="page-description">{description}</div>', unsafe_allow_html=True)


def citations(sources: list[RetrievedChunk], key_prefix: str = "source") -> None:
    if not sources:
        return
    st.markdown("**Sources**")
    for index, source in enumerate(sources, start=1):
        chunk = source.chunk
        title = f"Source {index} — {chunk.document_name}, PDF page {chunk.page_number}"
        with st.expander(title):
            st.markdown(chunk.text)


def source_from_payload(item: dict) -> RetrievedChunk:
    from rag.models import TextChunk
    chunk = TextChunk(item["chunk_id"], item["document_id"], item["document_name"],
                      item.get("role", "Reference Textbook"), int(item["page_number"]),
                      item["text"], int(item.get("token_count", 0)))
    return RetrievedChunk(chunk, float(item.get("score", 0.0)))


def source_payload(source: RetrievedChunk) -> dict:
    return {**source.chunk.metadata(), "text": source.chunk.text,
            "score": source.score, "role": source.chunk.role}
