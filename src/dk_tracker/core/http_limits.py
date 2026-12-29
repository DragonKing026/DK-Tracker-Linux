"""One HTTP request with a cap on the size and the total time of the answer.

httpx limits only the pause between two pieces of an answer (its timeout), so an endless or a very slow
one would fill the memory or hold the worker thread, and with it every later action, for good.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from typing import Any

import httpx

from .errors import ApiError, ErrorKind

MAX_BYTES = 50_000_000  # after decompression; the largest page (500 entries) is well under 2 MB
MAX_SECONDS = 60.0
# The body is already decoded and complete: these would describe the one that travelled.
_BODY_HEADERS = ("content-encoding", "content-length", "transfer-encoding")


def fetch(
    http: httpx.Client,
    method: str,
    path: str,
    *,
    max_bytes: int = MAX_BYTES,
    max_seconds: float = MAX_SECONDS,
    clock: Callable[[], float] = time.monotonic,
    **kwargs: Any,
) -> httpx.Response:
    """The whole response, as `http.request` gives it; ApiError when it is too big or takes too long."""
    deadline = clock() + max_seconds
    body = bytearray()
    with http.stream(method, path, **kwargs) as response:
        for chunk in response.iter_bytes():
            body += chunk
            if len(body) > max_bytes:
                raise ApiError(ErrorKind.BAD_RESPONSE, response.status_code, "response too large")
            if clock() > deadline:
                raise ApiError(ErrorKind.TIMEOUT, 0, "response took too long")
    headers = [(k, v) for k, v in response.headers.multi_items() if k.lower() not in _BODY_HEADERS]
    return httpx.Response(
        response.status_code, headers=headers, content=bytes(body), request=response.request
    )
