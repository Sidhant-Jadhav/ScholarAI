from rag.evaluation import hit_at_k


def test_hit_at_k():
    assert hit_at_k(["b", "a"], {"a"}, 2) == 1.0
    assert hit_at_k(["b"], {"a"}, 1) == 0.0
