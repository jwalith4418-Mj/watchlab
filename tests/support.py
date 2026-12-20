"""Test doubles: recorded responses, a fake transport and a clock that does not wait."""

from __future__ import annotations

import json
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any

from watchlab.http import Response

FIXTURES = Path(__file__).parent / "fixtures"

Handler = Callable[[str, str, bytes | None], Response]


def fixture_json(name: str) -> Any:
    return json.loads((FIXTURES / name).read_text())


def fixture_bytes(name: str) -> bytes:
    return (FIXTURES / name).read_bytes()


def json_response(
    payload: Any,
    status: int = 200,
    headers: Mapping[str, str] | None = None,
) -> Response:
    body = payload if isinstance(payload, bytes) else json.dumps(payload).encode("utf-8")
    return Response(status=status, headers=dict(headers or {}), body=body, url="")


class FakeTransport:
    """Answers from a handler and records every request. Never opens a socket."""

    def __init__(self, handler: Handler) -> None:
        self.handler = handler
        self.calls: list[tuple[str, str, bytes | None]] = []

    def send(
        self,
        method: str,
        url: str,
        *,
        headers: Mapping[str, str] | None = None,
        body: bytes | None = None,
        timeout: float = 10.0,
    ) -> Response:
        self.calls.append((method, url, body))
        return self.handler(method, url, body)

    @property
    def urls(self) -> list[str]:
        return [url for _, url, _ in self.calls]


class FakeClock:
    """A monotonic clock that only moves when something sleeps."""

    def __init__(self, start: float = 1000.0) -> None:
        self.now = start
        self.sleeps: list[float] = []

    def __call__(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.sleeps.append(seconds)
        self.now += seconds


def rpc_method(body: bytes | None) -> str:
    if not body:
        return ""
    payload = json.loads(body.decode("utf-8"))
    method = payload.get("method")
    return method if isinstance(method, str) else ""


def ethereum_fixture(method: str) -> str:
    """Map an RPC method name to its recorded response file."""
    return f"ethereum_{method.removeprefix('eth_')}.json"


def no_limit(clock: FakeClock):
    """A rate limiter that never waits, so a test can assert on backoff alone."""
    from watchlab.http import RateLimiter

    return RateLimiter(min_interval=0, clock=clock, sleep=clock.sleep)
