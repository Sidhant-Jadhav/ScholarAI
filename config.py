"""Central application settings, loaded from environment or Streamlit secrets."""
from __future__ import annotations

import os
from dataclasses import dataclass
from urllib.parse import urlparse

from dotenv import load_dotenv

load_dotenv()


def _secret(name: str, default: str = "") -> str:
    """Read a setting from environment first, then Streamlit secrets if available."""
    value = os.getenv(name)
    if value is not None:
        return value
    try:
        import streamlit as st

        return str(st.secrets.get(name, default))
    except Exception:
        return default


def _deployment_mode() -> str:
    """Honor an explicit mode; otherwise recognize Streamlit Community Cloud URLs."""
    configured = _secret("DEPLOYMENT_MODE", "auto").strip().lower()
    if configured in {"local", "cloud"}:
        return configured
    if os.getenv("IS_STREAMLIT_CLOUD", "").lower() in {"1", "true", "yes"}:
        return "cloud"
    try:
        import streamlit as st
        context = st.context
        request_url = getattr(context, "url", "")
        host = urlparse(request_url).hostname or ""
        if not host:
            host = str(context.headers.get("host", "")).split(":", 1)[0]
        if host.endswith(".streamlit.app"):
            return "cloud"
    except Exception:
        pass
    return "local"


@dataclass(frozen=True)
class Settings:
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    llm_provider: str = _secret("LLM_PROVIDER", "groq")
    llm_model: str = _secret("LLM_MODEL", "openai/gpt-oss-20b")
    groq_api_key: str = _secret("GROQ_API_KEY")
    top_k: int = int(_secret("TOP_K", "5"))
    min_relevance_score: float = float(_secret("MIN_RELEVANCE_SCORE", "0.30"))
    chunk_tokens: int = int(_secret("CHUNK_TOKENS", "200"))
    chunk_overlap: int = int(_secret("CHUNK_OVERLAP", "35"))
    deployment_mode: str = _deployment_mode()
    local_max_upload_mb: int = int(_secret("LOCAL_MAX_UPLOAD_MB", "100"))
    local_max_pdf_pages: int = int(_secret("LOCAL_MAX_PDF_PAGES", "2000"))
    cloud_max_upload_mb: int = int(_secret("CLOUD_MAX_UPLOAD_MB", "10"))
    cloud_max_pdf_pages: int = int(_secret("CLOUD_MAX_PDF_PAGES", "150"))
    local_max_documents: int = int(_secret("LOCAL_MAX_DOCUMENTS", "50"))
    local_max_session_mb: int = int(_secret("LOCAL_MAX_SESSION_MB", "1000"))
    local_max_session_pages: int = int(_secret("LOCAL_MAX_SESSION_PAGES", "10000"))
    cloud_max_documents: int = int(_secret("CLOUD_MAX_DOCUMENTS", "3"))
    cloud_max_session_mb: int = int(_secret("CLOUD_MAX_SESSION_MB", "30"))
    cloud_max_session_pages: int = int(_secret("CLOUD_MAX_SESSION_PAGES", "500"))
    embedding_chunks_batch: int = int(_secret("EMBEDDING_CHUNKS_BATCH", "128"))
    embedding_encode_batch: int = int(_secret("EMBEDDING_ENCODE_BATCH", "32"))
    cloud_embedding_chunks_batch: int = int(_secret("CLOUD_EMBEDDING_CHUNKS_BATCH", "16"))
    cloud_embedding_encode_batch: int = int(_secret("CLOUD_EMBEDDING_ENCODE_BATCH", "8"))
    cloud_max_top_k: int = int(_secret("CLOUD_MAX_TOP_K", "4"))
    local_max_top_k: int = int(_secret("LOCAL_MAX_TOP_K", "12"))
    cloud_max_context_chars: int = int(_secret("CLOUD_MAX_CONTEXT_CHARS", "8000"))
    local_max_context_chars: int = int(_secret("LOCAL_MAX_CONTEXT_CHARS", "16000"))
    cloud_max_question_chars: int = int(_secret("CLOUD_MAX_QUESTION_CHARS", "4000"))
    local_max_question_chars: int = int(_secret("LOCAL_MAX_QUESTION_CHARS", "12000"))
    cloud_max_answer_tokens: int = int(_secret("CLOUD_MAX_ANSWER_TOKENS", "600"))
    local_max_answer_tokens: int = int(_secret("LOCAL_MAX_ANSWER_TOKENS", "1200"))
    cloud_max_question_batch: int = int(_secret("CLOUD_MAX_QUESTION_BATCH", "3"))
    local_max_question_batch: int = int(_secret("LOCAL_MAX_QUESTION_BATCH", "20"))
    cloud_session_requests: int = int(_secret("CLOUD_SESSION_REQUESTS", "10"))
    cloud_session_window_minutes: int = int(_secret("CLOUD_SESSION_WINDOW_MINUTES", "10"))
    app_requests_per_minute: int = int(_secret("APP_REQUESTS_PER_MINUTE", "20"))
    llm_timeout_seconds: int = int(_secret("LLM_TIMEOUT_SECONDS", "30"))

    @property
    def max_upload_mb(self) -> int:
        """Effective per-file upload limit for the selected deployment mode."""
        return self.cloud_max_upload_mb if self.deployment_mode == "cloud" else self.local_max_upload_mb

    @property
    def max_pdf_pages(self) -> int:
        """Effective total page limit for the selected deployment mode."""
        return self.cloud_max_pdf_pages if self.deployment_mode == "cloud" else self.local_max_pdf_pages

    @property
    def max_documents(self) -> int:
        return self.cloud_max_documents if self.deployment_mode == "cloud" else self.local_max_documents

    @property
    def max_session_bytes(self) -> int:
        mb = self.cloud_max_session_mb if self.deployment_mode == "cloud" else self.local_max_session_mb
        return mb * 1024 * 1024

    @property
    def max_session_pages(self) -> int:
        return self.cloud_max_session_pages if self.deployment_mode == "cloud" else self.local_max_session_pages

    @property
    def max_top_k(self) -> int:
        return self.cloud_max_top_k if self.deployment_mode == "cloud" else self.local_max_top_k

    @property
    def max_context_chars(self) -> int:
        return self.cloud_max_context_chars if self.deployment_mode == "cloud" else self.local_max_context_chars

    @property
    def max_question_chars(self) -> int:
        return self.cloud_max_question_chars if self.deployment_mode == "cloud" else self.local_max_question_chars

    @property
    def max_answer_tokens(self) -> int:
        return self.cloud_max_answer_tokens if self.deployment_mode == "cloud" else self.local_max_answer_tokens

    @property
    def max_question_batch(self) -> int:
        return self.cloud_max_question_batch if self.deployment_mode == "cloud" else self.local_max_question_batch

    @property
    def embedding_batch_limits(self) -> tuple[int, int]:
        if self.deployment_mode == "cloud":
            return self.cloud_embedding_chunks_batch, self.cloud_embedding_encode_batch
        return self.embedding_chunks_batch, self.embedding_encode_batch


settings = Settings()
