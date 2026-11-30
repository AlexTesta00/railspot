import json
import math
from datetime import UTC, datetime
lazy from pathlib import Path

import pytest

from railspot_api.domain.navigation import Incline, Movement, Passage
from railspot_api.domain.provenance import Known, Status, Unknown
from railspot_api.domain.rolling_stock import Side
from railspot_api.domain.station_layout import (
    EdgeOrigin,
    StationLayout,
    walk_bounds,
    walk_checks,
    walking_distances,
)
from railspot_api.domain.walk_steps import StepKind
from railspot_api.infrastructure.layout_codec import layout_from_json, layout_to_json
from railspot_api.infrastructure.osm import OsmError, read_osm
from station_testing import (
    ISLAND_AXIS_M,
    ORIGIN,
    PLANE,
    SHORTEST_1_TO_3_M,
    STEP_FREE_1_TO_3_M,
    synthetic_station,
    write_station,
)

RETRIEVED_AT = datetime(2026, 11, 29, 10, tzinfo=UTC)


def _layout(directory: Path, document: dict[str, object] | None = None) -> StationLayout:
    return read_osm(write_station(directory, document), "synthetic", ORIGIN, RETRIEVED_AT)


def test_platform_edges_follow_the_derivation_rules(tmp_path: Path) -> None:
    layout = _layout(tmp_path)
    edges = {edge.track: edge for edge in layout.edges}

    assert sorted(edges) == ["1", "2", "3"], "tram and distant platforms are not train platforms"
    assert (edges["1"].origin, edges["3"].origin) == (
        EdgeOrigin.PLATFORM_AREA,
        EdgeOrigin.PLATFORM_EDGE,
    )
    assert math.isclose(edges["1"].length_m, ISLAND_AXIS_M, abs_tol=1e-6)
    assert math.isclose(edges["3"].length_m, 200.0, abs_tol=1e-6)
    assert edges["1"].axis[0].lon < edges["1"].axis[-1].lon, "axes start at their western end"
    assert isinstance(edges["1"].platform_side, Known)
    assert edges["1"].platform_side.value is Side.LEFT
    assert isinstance(edges["2"].platform_side, Known)
    assert edges["2"].platform_side.value is Side.RIGHT
    assert edges["2"].platform_side.provenance.evidence == "https://www.openstreetmap.org/way/1002"
    assert isinstance(edges["3"].platform_side, Unknown)
    assert "no track '3'" in edges["3"].platform_side.reason
    assert edges["3"].provenance.evidence == "https://www.openstreetmap.org/way/3001"
    assert edges["3"].provenance.status is Status.INFERRED
    assert layout.provenance.observed_at == datetime(2026, 11, 29, 9, tzinfo=UTC)
    assert layout.tracks == ("1", "2", "3")


def test_walkways_never_cross_tracks_nor_enter_private_ways(tmp_path: Path) -> None:
    graph = _layout(tmp_path).graph

    assert 112 not in graph.nodes, "the node shared with track 2 is excluded"
    assert 501 not in graph.nodes, "the private walkway is excluded"
    assert graph.lifts == frozenset({203, 314})
    assert graph.unusable_lifts == frozenset()
    escalator = [arc for arc in graph.arcs if arc.movement is Movement.ESCALATOR]
    assert [(arc.source, arc.target) for arc in escalator] == [(402, 312)]


def test_paths_between_platforms_match_the_worked_example(tmp_path: Path) -> None:
    layout = _layout(tmp_path)

    shortest = layout.path("1", "3")
    step_free = layout.path("1", "3", step_free=True)
    back = layout.path("3", "1", step_free=True)

    assert shortest is not None
    assert math.isclose(shortest.length_m, SHORTEST_1_TO_3_M, abs_tol=1e-6)
    assert shortest.count(Movement.STAIRS) == 2
    assert step_free is not None
    assert math.isclose(step_free.length_m, STEP_FREE_1_TO_3_M, abs_tol=1e-6)
    assert set(step_free.nodes) & layout.graph.lifts == {203, 314}
    assert back is not None
    assert math.isclose(back.length_m, STEP_FREE_1_TO_3_M, abs_tol=1e-6)


def test_the_stored_form_keeps_the_layout(tmp_path: Path) -> None:
    layout = _layout(tmp_path)

    stored = json.loads(json.dumps(layout_to_json(layout)))
    restored = layout_from_json(stored)

    assert restored.edges == layout.edges
    assert restored.graph == layout.graph
    assert dict(restored.positions) == dict(layout.positions)
    assert dict(restored.platform_nodes) == dict(layout.platform_nodes)
    assert restored.provenance == layout.provenance
    assert restored.path("1", "3") == layout.path("1", "3")


def test_walks_read_step_by_step(tmp_path: Path) -> None:
    layout = _layout(tmp_path)
    shortest = layout.path("1", "3")
    step_free = layout.path("1", "3", step_free=True)
    assert shortest is not None
    assert step_free is not None

    steps = layout.steps(shortest)
    assert [(step.kind, step.incline, step.passage) for step in steps] == [
        (StepKind.STAIRS, Incline.DOWN, None),
        (StepKind.WALK, None, Passage.UNDERPASS),
        (StepKind.STAIRS, Incline.UP, None),
    ]
    assert [round(step.length_m, 6) for step in steps] == [8.0, 40.0, 10.0]
    lift, underpass, link, arrival = layout.steps(step_free)
    assert (lift.kind, arrival.kind) == (StepKind.LIFT, StepKind.LIFT)
    assert underpass.passage is Passage.UNDERPASS
    assert math.isclose(underpass.length_m, math.sqrt(89) + 40, abs_tol=1e-6), "the link joins it"
    assert math.isclose(link.length_m, math.sqrt(125), abs_tol=1e-6)


def test_layouts_stored_before_inclines_and_passages_still_read(tmp_path: Path) -> None:
    layout = _layout(tmp_path)
    stored = layout_to_json(layout)
    arcs = stored["arcs"]
    assert isinstance(arcs, list)
    stored.update(version=1, arcs=[arc[:6] for arc in arcs])

    restored = layout_from_json(stored)

    assert {(arc.incline, arc.passage) for arc in restored.graph.arcs} == {(None, None)}
    assert restored.path("1", "3") is not None


def test_walkways_keep_their_incline_and_passage(tmp_path: Path) -> None:
    arcs = {(arc.source, arc.target): arc for arc in _layout(tmp_path).graph.arcs}

    assert arcs[202, 401].incline is Incline.DOWN, "the stairs go down from the island"
    assert arcs[401, 202].incline is Incline.UP, "and up, travelled the other way"
    assert arcs[402, 313].incline is Incline.UP
    assert arcs[402, 312].incline is Incline.UP, "the escalator climbs"
    assert arcs[401, 402].passage is Passage.UNDERPASS
    assert arcs[402, 401].passage is Passage.UNDERPASS
    assert arcs[203, 401].incline is None
    assert arcs[203, 401].passage is None


@pytest.mark.parametrize(
    ("tags", "incline", "passage"),
    [
        ({"incline": "UP "}, Incline.UP, None),
        ({"incline": "down"}, Incline.DOWN, None),
        ({"incline": "12%"}, Incline.UP, None),
        ({"incline": "-3,5°"}, Incline.DOWN, None),
        ({"incline": "0%"}, None, None),
        ({"incline": "steep"}, None, None),
        ({"bridge": "yes"}, None, Passage.OVERPASS),
        ({"bridge": "no", "tunnel": "building_passage"}, None, None),
    ],
)
def test_inclines_and_passages_follow_the_tags(
    tmp_path: Path, tags: dict[str, str], incline: Incline | None, passage: Passage | None
) -> None:
    document = _extended(
        {"type": "way", "id": 4100, "nodes": [313, 315], "tags": {"highway": "footway", **tags}}
    )
    arcs = {(arc.source, arc.target): arc for arc in _layout(tmp_path, document).graph.arcs}

    assert arcs[313, 315].incline is incline
    assert arcs[313, 315].passage is passage


def _with(**changes: object) -> dict[str, object]:
    document = synthetic_station()
    document.update(changes)
    return document


@pytest.mark.parametrize(
    ("document", "message"),
    [
        ({"elements": "nope"}, "not an Overpass JSON document"),
        (_with(osm3s={"timestamp_osm_base": "yesterday"}), "unreadable timestamp"),
        (_with(elements=[{"type": "node", "id": 1, "lat": "north"}]), "node/1: unreadable element"),
        (
            _with(
                elements=[{"type": "way", "id": 7, "nodes": [1, 2], "tags": {"highway": "footway"}}]
            ),
            "way/7: nodes",
        ),
    ],
    ids=["no-elements", "bad-timestamp", "bad-node", "missing-nodes"],
)
def test_unreadable_extracts_name_the_element_at_fault(
    tmp_path: Path, document: dict[str, object], message: str
) -> None:
    with pytest.raises(OsmError, match=message):
        _layout(tmp_path, document)


def test_unreadable_files_are_reported(tmp_path: Path) -> None:
    with pytest.raises(OsmError, match="cannot read"):
        read_osm(tmp_path / "missing.json", "synthetic", ORIGIN, RETRIEVED_AT)
    broken = tmp_path / "broken.json"
    broken.write_text("{", encoding="utf-8")
    with pytest.raises(OsmError, match="invalid JSON"):
        read_osm(broken, "synthetic", ORIGIN, RETRIEVED_AT)


@pytest.mark.parametrize(
    ("change", "message"),
    [
        ({"version": 3}, "/version: expected 1 to 2"),
        ({"version": True}, "/version: expected 1 to 2"),
        ({"positions": [[1, 2]]}, "expected \\[node, lat, lon\\]"),
        ({"arcs": [[1, 2, 3.0]]}, "expected 8 fields"),
        ({"arcs": [[1, 2, 3.0, "walk", "yes", None, None, None]]}, "wheelchair must be"),
        ({"arcs": [[1, 2, 3.0, "fly", None, None, None, None]]}, "'fly' is not a valid Movement"),
        ({"arcs": [[1, 2, 3.0, "walk", None, 7, None, None]]}, "element must be"),
        ({"arcs": [[1, 2, 3.0, "walk", None, None, "sideways", None]]}, "not a valid Incline"),
        ({"arcs": [[1, 2, 3.0, "walk", None, None, None, "tube"]]}, "not a valid Passage"),
        ({"arcs": [["1", 2, 3.0, "walk", None, None, None, None]]}, "expected an integer"),
        ({"positions": [[1, "north", 12.0]]}, "could not convert"),
        ({"positions": [[1, [45.0, 12.0]]]}, "expected \\[node, lat, lon\\]"),
        ({"edges": [{"track": "1"}]}, "/edges/0"),
    ],
    ids=[
        "version",
        "boolean-version",
        "position",
        "arc-fields",
        "wheelchair",
        "movement",
        "element",
        "incline",
        "passage",
        "node-id",
        "latitude",
        "nested-position",
        "edge",
    ],
)
def test_corrupt_stored_layouts_are_rejected(
    tmp_path: Path, change: dict[str, object], message: str
) -> None:
    stored = layout_to_json(_layout(tmp_path))
    stored.update(change)
    with pytest.raises(ValueError, match=message):
        layout_from_json(stored)


def _extended(*elements: dict[str, object]) -> dict[str, object]:
    document = synthetic_station()
    document["elements"] = [*document["elements"], *elements]
    return document


def _node_at(identifier: int, x: float, y: float) -> dict[str, object]:
    point = PLANE.unproject(x, y)
    return {"type": "node", "id": identifier, "lat": point.lat, "lon": point.lon}


def test_relations_and_public_transport_platforms_are_platforms(tmp_path: Path) -> None:
    layout = _layout(
        tmp_path,
        _extended(
            *(_node_at(n, x, 50) for n, x in ((801, -50), (802, 50))),
            *(_node_at(n, x, 56) for n, x in ((803, 50), (804, -50))),
            {"type": "way", "id": 8002, "nodes": [801, 802, 803, 804, 801], "tags": {}},
            {
                "type": "relation",
                "id": 8001,
                "members": [
                    {"type": "way", "ref": 8002, "role": "outer"},
                    {"type": "way", "ref": 9999, "role": "outer"},
                ],
                "tags": {"railway": "platform", "type": "multipolygon", "ref": "6"},
            },
            *(_node_at(n, x, 42) for n, x in ((811, -20), (812, 20))),
            {
                "type": "way",
                "id": 8011,
                "nodes": [811, 812],
                "tags": {"public_transport": "platform", "train": "yes", "ref": "7"},
            },
            {
                "type": "way",
                "id": 8021,
                "nodes": [99991, 99992],
                "tags": {"railway": "platform", "ref": "8"},
            },
        ),
    )
    edges = {edge.track: edge for edge in layout.edges}

    assert (edges["6"].origin, edges["7"].origin) == (
        EdgeOrigin.PLATFORM_AREA,
        EdgeOrigin.PLATFORM_LINE,
    )
    assert edges["6"].provenance.evidence == "https://www.openstreetmap.org/relation/8001"
    assert math.isclose(edges["6"].length_m, math.hypot(100, 6), abs_tol=1e-6)
    assert "8" not in edges, "a platform whose nodes are missing from the extract has no axis"
    assert {"6", "7"} <= set(layout.tracks)


def test_platforms_on_a_numbered_track_have_no_side(tmp_path: Path) -> None:
    layout = _layout(
        tmp_path,
        _extended(
            *(_node_at(n, x, -5) for n, x in ((821, -60), (822, 60))),
            {
                "type": "way",
                "id": 8031,
                "nodes": [821, 822],
                "tags": {"railway": "platform", "ref": "1"},
            },
        ),
    )
    on_track = next(e for e in layout.edges if e.provenance.evidence.endswith("/way/8031"))  # type: ignore[union-attr] # Every edge has evidence.

    assert isinstance(on_track.platform_side, Unknown)
    assert "lies on the axis" in on_track.platform_side.reason


def test_extracts_without_a_timestamp_and_degenerate_platforms(tmp_path: Path) -> None:
    document = synthetic_station()
    del document["osm3s"]
    assert _layout(tmp_path, document).provenance.observed_at is None
    with pytest.raises(OsmError, match="way/8041: an axis needs two distinct ends"):
        _layout(
            tmp_path,
            _extended(
                _node_at(841, 10, 43),
                {
                    "type": "way",
                    "id": 8041,
                    "nodes": [841, 841],
                    "tags": {"railway": "platform", "ref": "4"},
                },
            ),
        )


def test_walks_between_every_pair_of_tracks(tmp_path: Path) -> None:
    layout = _layout(tmp_path)

    walks = walking_distances(layout)
    step_free = walking_distances(layout, step_free=True)

    assert walks["1", "1"] == 0.0
    assert math.isclose(walks["1", "3"], SHORTEST_1_TO_3_M, abs_tol=1e-6)
    assert math.isclose(walks["3", "1"], SHORTEST_1_TO_3_M, abs_tol=1e-6)
    assert math.isclose(step_free["1", "3"], STEP_FREE_1_TO_3_M, abs_tol=1e-6)
    assert set(walks) == {(a, b) for a in ("1", "2", "3") for b in ("1", "2", "3")}


def test_walk_bounds_add_the_platform_lengths(tmp_path: Path) -> None:
    layout = _layout(tmp_path)
    checks = walk_checks(layout)

    bounds = walk_bounds(layout, checks)

    # The island's outline comes nearest the platform of track 3 at x = 150: 12 m against 40 m.
    assert checks["1", "3"].distance_m == pytest.approx(28.0, abs=1e-6)
    assert all(check.plausible for check in checks.values())

    assert bounds["1", "1"].start_m == 0.0
    assert bounds["1", "1"].end_m == pytest.approx(ISLAND_AXIS_M)
    assert bounds["1", "2"].end_m == pytest.approx(2 * ISLAND_AXIS_M)
    assert bounds["1", "3"].start_m == pytest.approx(SHORTEST_1_TO_3_M)
    assert bounds["1", "3"].end_m == pytest.approx(SHORTEST_1_TO_3_M + ISLAND_AXIS_M + 200.0)
