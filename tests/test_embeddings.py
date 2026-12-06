import numpy as np
from concurrent.futures import ThreadPoolExecutor

from rag.embeddings import Embedder


class FakeModel:
    def get_sentence_embedding_dimension(self):
        return 3

    def encode(self, texts, **kwargs):
        return np.array([[1, 2, 3] for _ in texts], dtype=np.float32)


def test_embedding_dimensions_and_normalization(monkeypatch):
    monkeypatch.setattr("rag.embeddings.load_embedding_model", lambda name: FakeModel())
    embedder = Embedder("test-model")
    vectors = embedder.encode(["one", "two"])
    assert embedder.dimension == 3
    assert vectors.shape == (2, 3)
    assert np.allclose(np.linalg.norm(vectors, axis=1), 1.0)


def test_empty_embedding_batch_has_expected_shape(monkeypatch):
    monkeypatch.setattr("rag.embeddings.load_embedding_model", lambda name: FakeModel())
    embedder = Embedder("test-model")
    assert embedder.encode([]).shape == (0, 3)


def test_model_load_is_shared_when_sessions_initialize_concurrently(monkeypatch):
    import rag.embeddings as embeddings
    created = []
    monkeypatch.setattr(embeddings, "_model_cache", {})
    monkeypatch.setattr(embeddings, "SentenceTransformer", lambda name, device: created.append(FakeModel()) or created[-1])
    with ThreadPoolExecutor(max_workers=8) as pool:
        models = list(pool.map(lambda _: embeddings.load_embedding_model("shared-test-model"), range(16)))
    assert len(created) == 1
    assert all(model is created[0] for model in models)
