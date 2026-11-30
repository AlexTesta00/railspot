import pytest
from starlette.requests import Request

from railspot_api.http import rate_limit
from railspot_api.http.observations import UNKNOWN_CLIENT, address_from
from railspot_api.http.rate_limit import RateLimiter


class Clock:
    """A monotonic clock the tests move by hand."""

    def __init__(self) -> None:
        """Start at an arbitrary instant."""
        self.now = 1_000.0

    def __call__(self) -> float:
        """The current instant, in seconds."""
        return self.now


def test_requests_beyond_the_limit_wait_until_the_window_frees_one() -> None:
    clock = Clock()
    limiter = RateLimiter(limit=2, window_s=60, clock=clock, secret=b"test")

    assert limiter.wait("203.0.113.7") == 0
    clock.now += 10
    assert limiter.wait("203.0.113.7") == 0
    clock.now += 5
    assert limiter.wait("203.0.113.7") == pytest.approx(45)
    assert limiter.wait("198.51.100.4") == 0, "each address has its own limit"
    clock.now += 46
    assert limiter.wait("203.0.113.7") == 0


def test_the_table_of_clients_stays_bounded(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(rate_limit, "MAX_KEYS", 2)
    clock = Clock()
    limiter = RateLimiter(limit=1, window_s=60, clock=clock, secret=b"test")

    limiter.wait("a")
    clock.now += 1
    limiter.wait("b")
    clock.now += 1
    limiter.wait("c")

    assert limiter.wait("a") == 0, "the oldest client was forgotten to make room"
    clock.now += 120
    assert limiter.wait("d") == 0
    assert limiter.wait("e") == 0, "idle clients are forgotten first"


@pytest.mark.parametrize(("limit", "window"), [(0, 60), (1, 0)])
def test_a_limit_needs_requests_and_a_window(limit: int, window: float) -> None:
    with pytest.raises(ValueError, match="at least one request"):
        RateLimiter(limit=limit, window_s=window)


def _request(headers: list[tuple[bytes, bytes]], client: tuple[str, int] | None) -> Request:
    return Request({"type": "http", "headers": headers, "client": client})


def test_the_client_address_comes_from_the_trusted_header_or_the_peer() -> None:
    by_header = address_from("X-Real-IP")
    by_peer = address_from(None)
    forwarded = _request([(b"x-real-ip", b" 203.0.113.7 ")], ("10.0.0.2", 1234))

    assert by_header(forwarded) == "203.0.113.7"
    assert by_header(_request([], ("10.0.0.2", 1234))) == UNKNOWN_CLIENT
    assert by_peer(forwarded) == "10.0.0.2"
    assert by_peer(_request([], None)) == UNKNOWN_CLIENT
