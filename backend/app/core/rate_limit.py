"""Lightweight in-memory sliding-window rate limiter for FastAPI endpoints."""

from collections import defaultdict, deque
import math
import threading
import time
from typing import Callable

from fastapi import HTTPException, Request, status


class SlidingWindowRateLimiter:
    """Thread-safe per-key sliding-window rate limiter."""

    def __init__(self, *, max_requests: int, window_seconds: int) -> None:
        if max_requests <= 0:
            raise ValueError("max_requests must be positive")
        if window_seconds <= 0:
            raise ValueError("window_seconds must be positive")
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._hits: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def check(self, key: str) -> tuple[bool, int]:
        """Record a hit for key or reject with retry_after_seconds if limit exceeded."""
        now = time.monotonic()
        cutoff = now - self.window_seconds

        with self._lock:
            bucket = self._hits[key]
            while bucket and bucket[0] <= cutoff:
                bucket.popleft()

            if len(bucket) >= self.max_requests:
                retry_after = max(1, math.ceil(self.window_seconds - (now - bucket[0])))
                return False, retry_after

            bucket.append(now)
            return True, 0

    def clear(self) -> None:
        """Clear all recorded request timestamps."""
        with self._lock:
            self._hits.clear()


_registered_limiters: list[SlidingWindowRateLimiter] = []


def reset_rate_limiters() -> None:
    """Reset all registered rate limiters (primarily for isolated test runs)."""
    for limiter in _registered_limiters:
        limiter.clear()


def get_client_identifier(request: Request) -> str:
    """Resolve client IP address, honoring X-Forwarded-For behind reverse proxies."""
    forwarded_for = request.headers.get("x-forwarded-for", "")
    if forwarded_for:
        first_ip = forwarded_for.split(",")[0].strip()
        if first_ip:
            return first_ip
    if request.client and request.client.host:
        return request.client.host
    return "unknown"


def rate_limit(
    *,
    scope: str,
    max_requests: int,
    window_seconds: int,
) -> Callable[[Request], None]:
    """Create a FastAPI dependency enforcing a sliding-window rate limit per client IP."""
    limiter = SlidingWindowRateLimiter(
        max_requests=max_requests,
        window_seconds=window_seconds,
    )
    _registered_limiters.append(limiter)

    def _enforce_rate_limit(request: Request) -> None:
        client_id = get_client_identifier(request)
        allowed, retry_after = limiter.check(f"{scope}:{client_id}")
        if not allowed:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=(
                    f"Too many requests for {scope}. "
                    f"Please wait {retry_after} second(s) and try again."
                ),
                headers={"Retry-After": str(retry_after)},
            )

    return _enforce_rate_limit
