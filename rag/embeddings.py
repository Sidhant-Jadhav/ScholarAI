"""Local Sentence Transformer embeddings, normalized for cosine similarity."""
from __future__ import annotations

import threading

import numpy as np
from sentence_transformers import SentenceTransformer

_encode_lock = threading.RLock()
_model_load_lock = threading.Lock()
_model_cache: dict[str, SentenceTransformer] = {}


def load_embedding_model(model_name: str = "sentence-transformers/all-MiniLM-L6-v2"):
    """Load and cache one shared CPU model per model ID without concurrent duplicate loads."""
    with _model_load_lock:
        model = _model_cache.get(model_name)
        if model is None:
            model = SentenceTransformer(model_name, device="cpu")
            _model_cache[model_name] = model
        return model


class Embedder:
    def __init__(self, model_name: str = "sentence-transformers/all-MiniLM-L6-v2"):
        self.model = load_embedding_model(model_name)
        dimension_reader = getattr(self.model, "get_embedding_dimension", None)
        if dimension_reader is None:
            dimension_reader = self.model.get_sentence_embedding_dimension
        self.dimension = int(dimension_reader())

    def encode(self, texts: list[str], batch_size: int = 32) -> np.ndarray:
        if not texts:
            return np.empty((0, self.dimension), dtype="float32")
        with _encode_lock:
            vectors = self.model.encode(texts, batch_size=batch_size, convert_to_numpy=True,
                                        normalize_embeddings=True, show_progress_bar=False)
        vectors = np.asarray(vectors, dtype="float32")
        norms = np.linalg.norm(vectors, axis=1, keepdims=True)
        return np.divide(vectors, norms, out=np.zeros_like(vectors), where=norms > 0)
