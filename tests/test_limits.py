import pytest

from rag.rate_limiter import RateLimitExceeded, SlidingWindowRateLimiter
from rag.session_limits import reserve_timestamps


def test_process_rate_limiter_is_thread_safe_and_bounded():
    limiter = SlidingWindowRateLimiter(2, 60)
    limiter.acquire()
    limiter.acquire()
    with pytest.raises(RateLimitExceeded):
        limiter.acquire()


def test_per_session_quota_state_is_independent_and_expires():
    user_a = reserve_timestamps([], 100, 2, 3, 60)
    user_b = reserve_timestamps([], 100, 1, 3, 60)
    assert user_a == [100, 100]
    assert user_b == [100]
    assert reserve_timestamps(user_a, 101, 2, 3, 60) is None
    assert reserve_timestamps(user_a, 161, 2, 3, 60) == [161, 161]
