"""Pure per-session request quota helper; callers own and isolate the timestamps."""
from __future__ import annotations


def reserve_timestamps(existing: list[float], now: float, count: int,
                       limit: int, window_seconds: int) -> list[float] | None:
    active = [stamp for stamp in existing if now - stamp < window_seconds]
    if count < 0 or len(active) + count > limit:
        return None
    return active + [now] * count
