"""Rate limits, kept in memory. Enough for one server process.

They slow down password guessing and stop one visitor using up the free AI quota.
"""

import time
from collections import defaultdict, deque
from threading import Lock

from fastapi import HTTPException, Request

_calls: dict[tuple, deque] = defaultdict(deque)
_lock = Lock()


def clear() -> None:
    _calls.clear()


def allow(name: str, key: object, limit: int, seconds: int) -> None:
    """Count one call. Raises 429 when `key` has made `limit` calls in the last `seconds`."""
    now = time.monotonic()
    with _lock:
        calls = _calls[name, key]
        while calls and calls[0] <= now - seconds:
            calls.popleft()
        if len(calls) >= limit:
            wait = int(calls[0] + seconds - now) + 1
            raise HTTPException(429, f"Too many tries. Please wait {wait} seconds.", {"Retry-After": str(wait)})
        calls.append(now)


def address(request: Request) -> str:
    """The caller's address. Behind a host's proxy it arrives in X-Forwarded-For.

    A caller can fake that header, so anything that matters is also limited per account.
    """
    forwarded = request.headers.get("x-forwarded-for", "").split(",")[0].strip()
    return forwarded or (request.client.host if request.client else "unknown")
