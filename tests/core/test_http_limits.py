"""The cap on the size and the total time of an answer (core/http_limits.py)."""

import gzip
import itertools
import json

import httpx
import pytest

from dk_tracker.core.errors import ApiError, ErrorKind
from dk_tracker.core.holidays import MAX_BYTES, HolidayService
from dk_tracker.core.http_limits import fetch
from dk_tracker.core.kimai_client import KimaiClient

from .fakes import NOW


def http(response):
    return httpx.Client(
        base_url="https://kimai.test", transport=httpx.MockTransport(lambda _request: response)
    )


def test_an_answer_within_the_limits_is_whole():
    packed = httpx.Response(
        200,
        headers={"Content-Encoding": "gzip", "X-Total-Pages": "3"},
        content=gzip.compress(b'{"a": "\xc4\x85"}'),
    )
    answer = fetch(http(packed), "GET", "/x")
    assert (answer.json(), answer.headers["X-Total-Pages"]) == ({"a": "ą"}, "3")
    assert answer.request.url == "https://kimai.test/x"


def test_an_endless_answer_is_cut_at_the_limit():
    sent = itertools.count()

    def endless():
        while True:
            next(sent)
            yield b"x" * 1000

    with pytest.raises(ApiError) as caught:
        fetch(http(httpx.Response(200, content=endless())), "GET", "/x", max_bytes=10_000)
    assert caught.value.kind is ErrorKind.BAD_RESPONSE
    assert next(sent) < 20


def test_the_size_counts_after_decompression():
    packed = httpx.Response(200, headers={"Content-Encoding": "gzip"}, content=gzip.compress(b"0" * 100_000))
    with pytest.raises(ApiError):
        fetch(http(packed), "GET", "/x", max_bytes=10_000)


def test_a_slow_drip_ends_at_the_deadline():
    ticks = itertools.count(step=10)
    with pytest.raises(ApiError) as caught:
        fetch(
            http(httpx.Response(200, content=iter([b"x"] * 100))),
            "GET",
            "/x",
            max_seconds=60,
            clock=lambda: next(ticks),
        )
    assert caught.value.kind is ErrorKind.TIMEOUT


def test_both_clients_use_the_limits(monkeypatch, tmp_path):
    monkeypatch.setitem(fetch.__kwdefaults__, "max_bytes", 1000)
    kimai = KimaiClient(
        "https://kimai.test",
        "t",
        transport=httpx.MockTransport(lambda _r: httpx.Response(200, content=iter([b" " * 600] * 2))),
    )
    with pytest.raises(ApiError, match="too large"):
        kimai.me()
    big = json.dumps(["x" * MAX_BYTES]).encode()
    transport = httpx.MockTransport(lambda _r: httpx.Response(200, content=big))
    with pytest.raises(ApiError, match="too large"):
        HolidayService(tmp_path / "holidays.json", transport=transport).sync("PL", NOW)
