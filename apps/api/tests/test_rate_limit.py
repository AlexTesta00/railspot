"""Limits of requests per client, in memory (D-0061, D-0067)."""

import itertools
import math

import pytest
from hypothesis import given
from hypothesis import strategies as st
from starlette.requests import Request

from railspot_api.http import rate_limit
from railspot_api.http.rate_limit import (
    UNKNOWN_CLIENT,
    ClientTable,
    SteadyRateLimiter,
    WindowLimiter,
    address_from,
    client_of,
)

ADDRESS = "203.0.113.7"
STEPS = st.lists(st.floats(min_value=0, max_value=3), min_size=1, max_size=80)
"""Seconds between successive requests of one client."""


class Clock:
    """A monotonic clock the tests move by hand."""

    def __init__(self) -> None:
        """Start at an arbitrary instant."""
        self.now = 1_000.0

    def __call__(self) -> float:
        """The current instant, in seconds."""
        return self.now


def _caught_up(tat: float, now: float) -> bool:
    return tat <= now


@pytest.mark.parametrize(
    ("address", "client"),
    [
        ("203.0.113.7", "203.0.113.7"),
        ("2001:db8:1:2:3:4:5:6", "2001:db8:1:2::/64"),
        ("2001:DB8:1:2::9", "2001:db8:1:2::/64"),
        ("::ffff:203.0.113.7", "203.0.113.7"),
        (UNKNOWN_CLIENT, UNKNOWN_CLIENT),
    ],
)
def test_an_ipv6_client_is_its_network(address: str, client: str) -> None:
    assert client_of(address) == client


def test_keys_hide_the_client_under_the_secret() -> None:
    table: ClientTable[float] = ClientTable(b"one", idle=_caught_up)
    other: ClientTable[float] = ClientTable(b"two", idle=_caught_up)

    key = table.key("2001:db8:1:2::1")

    assert key == table.key("2001:db8:1:2::2"), "one network, one client"
    assert key != table.key("2001:db8:1:3::1")
    assert key != other.key("2001:db8:1:2::1"), "keys depend on the secret of the process"
    assert b"2001" not in key
    assert len(key) == 32


def test_the_table_forgets_idle_clients_and_stays_bounded(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(rate_limit, "MAX_KEYS", 3)
    table: ClientTable[float] = ClientTable(b"test", idle=_caught_up)
    first, idle, busy, last = (table.key(name) for name in ("a", "b", "c", "d"))
    table.admitted(first, 50.0, now=0.0)
    table.admitted(idle, 2.0, now=1.0)
    table.admitted(busy, 90.0, now=1.0)

    table.admitted(last, 90.0, now=6.0)

    assert table.state(first) is None, "beyond the bound, the least recently admitted goes"
    assert table.state(idle) is None, "an idle client is forgotten"
    assert table.state(busy) == 90.0
    assert table.state(last) == 90.0
    assert len(table) == 2


def test_requests_beyond_the_window_limit_wait_until_the_window_frees_one() -> None:
    clock = Clock()
    limiter = WindowLimiter(limit=2, window_s=60, clock=clock, secret=b"test")

    assert limiter.wait(ADDRESS) == 0
    clock.now += 10
    assert limiter.wait(ADDRESS) == 0
    clock.now += 5
    assert limiter.wait(ADDRESS) == pytest.approx(45)
    assert limiter.wait("198.51.100.4") == 0, "each client has its own limit"
    clock.now += 46
    assert limiter.wait(ADDRESS) == 0


def test_the_window_limiter_forgets_the_least_recent_client_beyond_the_bound(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(rate_limit, "MAX_KEYS", 2)
    clock = Clock()
    limiter = WindowLimiter(limit=1, window_s=60, clock=clock, secret=b"test")

    limiter.wait("a")
    clock.now += 1
    limiter.wait("b")
    clock.now += 1
    limiter.wait("c")

    assert limiter.wait("a") == 0, "the least recently admitted client lost its count"
    assert limiter.wait("c") > 0, "a recent client keeps its count"


@pytest.mark.parametrize(("limit", "window"), [(0, 60), (1, 0)])
def test_a_window_limit_needs_requests_and_a_window(limit: int, window: float) -> None:
    with pytest.raises(ValueError, match="at least one request"):
        WindowLimiter(limit=limit, window_s=window)


@given(STEPS, st.integers(1, 6), st.sampled_from([1.0, 7.5, 60.0]))
def test_a_window_never_admits_more_than_its_limit(
    steps: list[float], limit: int, window: float
) -> None:
    clock = Clock()
    limiter = WindowLimiter(limit=limit, window_s=window, clock=clock, secret=b"test")
    admitted: list[float] = []

    for step in steps:
        clock.now += step
        wait = limiter.wait(ADDRESS)
        if wait > 0:
            clock.now += wait
            assert limiter.wait(ADDRESS) == 0, "a request is admitted once it has waited"
        admitted.append(clock.now)

    # Instants one window apart may differ by a rounding error of the clock arithmetic.
    for instant in admitted:
        assert sum(instant - window + 1e-6 < other <= instant for other in admitted) <= limit


def test_a_burst_is_admitted_then_requests_follow_the_steady_rate() -> None:
    clock = Clock()
    limiter = SteadyRateLimiter(rate_per_s=2, burst=3, clock=clock, secret=b"test")

    assert [limiter.wait(ADDRESS) for _ in range(3)] == [0, 0, 0]
    assert limiter.wait(ADDRESS) == pytest.approx(0.5)
    assert limiter.wait("198.51.100.4") == 0, "each client has its own limit"
    clock.now += 0.5
    assert limiter.wait(ADDRESS) == 0
    assert limiter.wait(ADDRESS) == pytest.approx(0.5)
    assert limiter.wait(ADDRESS) == pytest.approx(0.5), "a refused request is not counted"
    clock.now += 10
    assert [limiter.wait(ADDRESS) for _ in range(3)] == [0, 0, 0], "a quiet client has its burst"


def test_the_steady_rate_counts_an_ipv6_network_as_one_client() -> None:
    limiter = SteadyRateLimiter(rate_per_s=1, burst=1, clock=Clock(), secret=b"test")

    assert limiter.wait("2001:db8:1:2::1") == 0
    assert limiter.wait("2001:db8:1:2::2") == pytest.approx(1)
    assert limiter.wait("2001:db8:1:3::1") == 0


@pytest.mark.parametrize(("rate", "burst"), [(0, 1), (-1, 1), (1, 0)])
def test_a_steady_rate_needs_a_rate_and_a_burst(rate: float, burst: int) -> None:
    with pytest.raises(ValueError, match="positive rate"):
        SteadyRateLimiter(rate_per_s=rate, burst=burst)


@given(STEPS, st.sampled_from([0.5, 1.0, 2.0, 3.0, 10.0]), st.integers(1, 8))
def test_a_steady_rate_never_admits_more_than_its_burst_and_rate(
    steps: list[float], rate: float, burst: int
) -> None:
    clock = Clock()
    limiter = SteadyRateLimiter(rate_per_s=rate, burst=burst, clock=clock, secret=b"test")
    admitted: list[float] = []

    for step in steps:
        clock.now += step
        wait = limiter.wait(ADDRESS)
        if wait > 0:
            clock.now += wait
            assert limiter.wait(ADDRESS) == 0, "a request is admitted once it has waited"
        admitted.append(clock.now)

    for first, last in itertools.combinations(range(len(admitted)), 2):
        span = admitted[last] - admitted[first]
        assert last - first + 1 <= burst + math.floor(span * rate + 1e-6)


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
