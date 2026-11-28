import re
from datetime import date
lazy from collections.abc import Callable
lazy from pathlib import Path

import pytest

from railspot_api.domain.timetable import Mode
from railspot_api.infrastructure import gtfs
from railspot_api.infrastructure.gtfs import GtfsError, mode_of, public_numbers, read_gtfs

type Files = dict[str, str | None]
type Writer = Callable[[Files], Path]

CALENDAR_HEADER = (
    "service_id,monday,tuesday,wednesday,thursday,friday,saturday,sunday,start_date,end_date\n"
)


def test_a_valid_feed_is_read(write_gtfs: Writer, gtfs_base: Files) -> None:
    feed = read_gtfs(write_gtfs(gtfs_base), "synthetic-gtfs")

    assert [trip.trip_id for trip in feed.trips] == ["T1", "T3"]
    assert feed.trips[0].numbers == ("2612",)
    assert feed.trips[0].published_number == "02612"
    assert feed.skipped_trips == 1
    assert [route.mode for route in feed.routes] == [Mode.RAIL, Mode.BUS]
    assert feed.stops[2].location is None
    assert feed.first_service_date == date(2099, 11, 30)
    assert feed.last_service_date == date(2099, 12, 12)
    assert ("WEEKDAYS", date(2099, 12, 8)) not in feed.service_dates
    assert ("WEEKDAYS", date(2099, 12, 12)) in feed.service_dates
    assert {stop_time.trip_id for stop_time in feed.stop_times} == {"T1", "T3"}
    assert len(feed.sha256) == 64


@pytest.mark.parametrize(
    ("source", "published", "numbers"),
    [
        ("trenord-gtfs", "RE_80 - 25510", ("25510",)),
        ("trenord-gtfs", "R23 - 1012A", ("1012A",)),
        ("trenord-gtfs", "1001A", ("1001A",)),
        ("toscana-trenitalia-gtfs", "18389*18390", ("18389", "18390")),
        ("toscana-trenitalia-gtfs", "04042", ("4042",)),
        ("another-source", "04042", ("4042",)),
    ],
)
def test_each_source_writes_numbers_its_own_way(
    source: str, published: str, numbers: tuple[str, ...]
) -> None:
    assert public_numbers(source, published) == numbers


@pytest.mark.parametrize(
    ("route_type", "mode"),
    [
        (2, Mode.RAIL),
        (101, Mode.RAIL),
        (3, Mode.BUS),
        (200, Mode.BUS),
        (714, Mode.BUS),
        (0, Mode.OTHER),
        (1400, Mode.OTHER),
    ],
)
def test_route_types_map_to_modes(route_type: int, mode: Mode) -> None:
    assert mode_of(route_type) is mode


def _stop_times(base: Files) -> str:
    return base["stop_times.txt"] or ""


CASES: list[tuple[Callable[[Files], Files], str]] = [
    (lambda _: {"agency.txt": None}, "agency.txt: missing from the archive"),
    (
        lambda _: {"routes.txt": "route_id,agency_id\nR1,1\n"},
        "routes.txt: missing columns ['route_type']",
    ),
    (
        lambda _: {"calendar.txt": None, "calendar_dates.txt": None},
        "neither calendar.txt nor calendar_dates.txt",
    ),
    (lambda _: {"agency.txt": "agency_id,agency_name,agency_timezone\n"}, "agency.txt: no agency"),
    (
        lambda _: {"agency.txt": "agency_id,agency_name,agency_timezone\n1,A,Mars/Olympus\n"},
        "unknown time zone 'Mars/Olympus'",
    ),
    (
        lambda _: {
            "agency.txt": "agency_id,agency_name,agency_timezone\n"
            "1,A,Europe/Rome\n2,B,Europe/London\n"
        },
        "must share a time zone",
    ),
    (
        lambda _: {
            "agency.txt": "agency_id,agency_name,agency_timezone\n,A,Europe/Rome\n2,B,Europe/Rome\n"
        },
        "agency_id is required",
    ),
    (
        lambda _: {"stops.txt": "stop_id,stop_name,stop_lat,stop_lon\nS1,Alpha,95,9\n"},
        "stops.txt, line 2: invalid position",
    ),
    (
        lambda _: {"stops.txt": "stop_id,stop_name\nS1,Alpha\nS1,Again\n"},
        "stops.txt, line 3: duplicate id 'S1'",
    ),
    (lambda _: {"stops.txt": "stop_id,stop_name\nS1,\n"}, "stops.txt, line 2: stop_name is empty"),
    (
        lambda _: {"routes.txt": "route_id,agency_id,route_type\nR1,9,2\n"},
        "routes.txt, line 2: unknown agency '9'",
    ),
    (
        lambda _: {"routes.txt": "route_id,agency_id,route_type\nR1,1,rail\n"},
        "route_type is not an integer",
    ),
    (
        lambda _: {"calendar.txt": CALENDAR_HEADER + "W,1,1,1,1,1,0,0,20991130,20991213\n" * 2},
        "duplicate service 'W'",
    ),
    (
        lambda _: {"calendar.txt": CALENDAR_HEADER + "WEEKDAYS,1,1,1,1,1,0,0,20991213,20991130\n"},
        "calendar.txt, line 2: weekly pattern starts on",
    ),
    (
        lambda _: {"calendar_dates.txt": "service_id,date,exception_type\nEXTRA,2099-12-01,1\n"},
        "not a YYYYMMDD date",
    ),
    (
        lambda _: {"calendar_dates.txt": "service_id,date,exception_type\nEXTRA,20991201,3\n"},
        "exception_type must be 1 or 2",
    ),
    (
        lambda _: {
            "calendar_dates.txt": "service_id,date,exception_type\n"
            "EXTRA,20991201,1\nEXTRA,20991201,2\n"
        },
        "both added and removed",
    ),
    (
        lambda base: {"stop_times.txt": _stop_times(base) + "T1,25:00:00,,S9,4\n"},
        "unknown stop 'S9'",
    ),
    (
        lambda base: {"stop_times.txt": _stop_times(base).replace("24:40:00", "24:61:00")},
        "arrival_time: invalid service time",
    ),
    (
        lambda base: {"stop_times.txt": _stop_times(base).replace("24:40:00", "24:05:00")},
        "stop_times.txt, lines 2-4: times of trip 'T1' go backwards",
    ),
    (
        lambda base: {"stop_times.txt": _stop_times(base) + "T9,10:00:00,10:00:00,S1,1\n"},
        "stop times of unknown trips, for example 'T9'",
    ),
    (
        lambda base: {"trips.txt": (base["trips.txt"] or "") + "R9,WEEKDAYS,T4,X,1\n"},
        "trips.txt, line 5: unknown route 'R9'",
    ),
    (
        lambda base: {"trips.txt": (base["trips.txt"] or "") + "R1,NEVER,T4,X,1\n"},
        "trips.txt, line 5: unknown service 'NEVER'",
    ),
    (
        lambda base: {"trips.txt": (base["trips.txt"] or "") + "R1,WEEKDAYS,T1,X,1\n"},
        "trips.txt, line 5: duplicate id 'T1'",
    ),
    (
        lambda base: {"trips.txt": (base["trips.txt"] or "") + "R1,WEEKDAYS,T5,X,5\n"},
        "trip 'T5' has no stop times",
    ),
    (
        lambda _: {
            "calendar.txt": None,
            "calendar_dates.txt": "service_id,date,exception_type\n"
            "WEEKDAYS,20991201,2\nEXTRA,20991201,2\n",
        },
        "the timetable has no service date",
    ),
]


@pytest.mark.parametrize(("change", "message"), CASES, ids=[message for _, message in CASES])
def test_malformed_feeds_are_rejected_with_their_location(
    write_gtfs: Writer, gtfs_base: Files, change: Callable[[Files], Files], message: str
) -> None:
    with pytest.raises(GtfsError) as raised:
        read_gtfs(write_gtfs(gtfs_base | change(gtfs_base)), "synthetic-gtfs")

    assert message in str(raised.value)


def test_unreadable_files_are_rejected(
    tmp_path: Path, write_gtfs: Writer, gtfs_base: Files, monkeypatch: pytest.MonkeyPatch
) -> None:
    with pytest.raises(GtfsError, match="cannot read the file"):
        read_gtfs(tmp_path / "missing.zip", "synthetic-gtfs")

    text = tmp_path / "text.zip"
    text.write_text("not a zip", encoding="utf-8")
    with pytest.raises(GtfsError, match="not a ZIP archive"):
        read_gtfs(text, "synthetic-gtfs")

    monkeypatch.setattr(gtfs, "MAX_ARCHIVE_BYTES", 10)
    with pytest.raises(GtfsError, match="larger than 10 bytes"):
        read_gtfs(write_gtfs(gtfs_base), "synthetic-gtfs")


def test_oversized_members_are_rejected(
    write_gtfs: Writer, gtfs_base: Files, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(gtfs, "MAX_MEMBER_BYTES", 10)

    with pytest.raises(GtfsError, match=re.escape("agency.txt: larger than 10 bytes")):
        read_gtfs(write_gtfs(gtfs_base), "synthetic-gtfs")


def test_a_single_agency_may_have_no_id(write_gtfs: Writer, gtfs_base: Files) -> None:
    feed = read_gtfs(
        write_gtfs(
            gtfs_base
            | {
                "agency.txt": "agency_name,agency_timezone\nSynthetic Rail,Europe/Rome\n",
                "routes.txt": "route_id,route_short_name,route_type\nR1,R1,2\nB1,B1,3\n",
            }
        ),
        "synthetic-gtfs",
    )

    assert feed.agencies[0].agency_id == gtfs.SINGLE_AGENCY
    assert {route.agency_id for route in feed.routes} == {gtfs.SINGLE_AGENCY}
