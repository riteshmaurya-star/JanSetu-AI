from __future__ import annotations

import time
from typing import Callable

from fastapi import HTTPException, Request, status


class RateLimiter:
    """In-memory sliding-window rate limiter with TTL cleanup."""

    def __init__(self, max_requests: int, window_seconds: int) -> None:
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._store: dict[str, list[float]] = {}
        self._last_cleanup: float = time.monotonic()
        self._cleanup_interval: float = 60.0

    def _cleanup(self) -> None:
        now = time.monotonic()
        if now - self._last_cleanup < self._cleanup_interval:
            return
        self._last_cleanup = now
        cutoff = now - self.window_seconds
        keys_to_delete = []
        for key, timestamps in self._store.items():
            self._store[key] = [t for t in timestamps if t > cutoff]
            if not self._store[key]:
                keys_to_delete.append(key)
        for key in keys_to_delete:
            del self._store[key]

    def check(self, key: str) -> None:
        self._cleanup()
        now = time.monotonic()
        cutoff = now - self.window_seconds
        timestamps = self._store.get(key, [])
        timestamps = [t for t in timestamps if t > cutoff]

        if len(timestamps) >= self.max_requests:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Too many requests. Please try again later.",
            )

        timestamps.append(now)
        self._store[key] = timestamps


_login_limiter = RateLimiter(max_requests=5, window_seconds=60)
_register_limiter = RateLimiter(max_requests=3, window_seconds=60)


def _get_client_ip(request: Request) -> str:
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        return forwarded.split(",")[0].strip()
    if request.client:
        return request.client.host
    return "unknown"


def rate_limit_login(request: Request) -> None:
    """Dependency: enforce login rate limit (5 req / 60 sec per IP)."""
    ip = _get_client_ip(request)
    _login_limiter.check(f"login:{ip}")


def rate_limit_register(request: Request) -> None:
    """Dependency: enforce register rate limit (3 req / 60 sec per IP)."""
    ip = _get_client_ip(request)
    _register_limiter.check(f"register:{ip}")
