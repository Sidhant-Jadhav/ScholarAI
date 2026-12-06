from types import SimpleNamespace

import pytest

from rag.llm import GroqProvider, LLMError
from tests.test_pipeline import source


@pytest.mark.parametrize(("status", "message"), [(429, "rate limit"), (503, "request failed")])
def test_api_rate_limit_and_failure_are_reported(status, message):
    provider = GroqProvider.__new__(GroqProvider)
    provider.model = "mock-model"

    class APIError(Exception):
        status_code = status

    def raise_error(**kwargs):
        raise APIError("mock failure")

    provider.client = SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=raise_error)))
    with pytest.raises(LLMError, match=message):
        provider.complete("q", [source()])
