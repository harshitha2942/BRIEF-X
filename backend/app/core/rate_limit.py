import threading
import time
from collections import deque
from typing import Deque, Dict

from app.core.errors import BriefReadyError


class RateLimitExceededError(BriefReadyError):
    def __init__(self, message: str = "Too many requests. Please slow down and try again shortly.") -> None:
        super().__init__(message=message, status_code=429, code="RATE_LIMIT_EXCEEDED")


_RATE_LOCK = threading.Lock()
_BUCKETS: Dict[str, Deque[float]] = {}
_MAX_KEYS = 2048


def enforce_rate_limit(bucket_key: str, max_requests: int = 60, window_seconds: int = 60) -> None:
    """Thread-safe in-memory sliding-window rate limiter with bounded bucket count."""
    now = time.monotonic()
    cutoff = now - window_seconds
    with _RATE_LOCK:
        if len(_BUCKETS) > _MAX_KEYS:
            # Evict stale buckets to keep Render memory bounded
            stale = [k for k, q in _BUCKETS.items() if not q or q[-1] < cutoff]
            for k in stale[: _MAX_KEYS // 2]:
                _BUCKETS.pop(k, None)
            if len(_BUCKETS) > _MAX_KEYS:
                _BUCKETS.clear()

        dq = _BUCKETS.get(bucket_key)
        if dq is None:
            dq = deque()
            _BUCKETS[bucket_key] = dq

        while dq and dq[0] < cutoff:
            dq.popleft()

        if len(dq) >= max_requests:
            raise RateLimitExceededError()

        dq.append(now)


def reset_rate_limits() -> None:
    """Clear rate-limit buckets (used in tests)."""
    with _RATE_LOCK:
        _BUCKETS.clear()
