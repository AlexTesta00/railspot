import itertools
import math

from hypothesis import given
from hypothesis import strategies as st

from railspot_api.domain.navigation import Arc, Incline, Movement, Passage, Path
from railspot_api.domain.walk_steps import SHORT_WALK_M, StepKind, WalkStep, walk_steps

NO_TRACKS: dict[int, tuple[str, ...]] = {}


def _path(*arcs: Arc) -> Path:
    return Path(nodes=(arcs[0].source, *(arc.target for arc in arcs)), arcs=arcs)


def _arc(  # noqa: PLR0913 # Each attribute of an arc can be set.
    source: int,
    target: int,
    length: float,
    movement: Movement = Movement.WALK,
    *,
    element: str | None = None,
    incline: Incline | None = None,
    passage: Passage | None = None,
) -> Arc:
    return Arc(
        source,
        target,
        length,
        movement,
        None,
        element=element,
        incline=incline,
        passage=passage,
    )


def test_a_walk_under_the_tracks_reads_stairs_down_underpass_stairs_up() -> None:
    path = _path(
        _arc(1, 2, 4.0, element="way/1"),
        _arc(2, 3, 8.0, Movement.STAIRS, element="way/2", incline=Incline.DOWN),
        _arc(3, 4, 3.0, Movement.STAIRS, element="way/3"),
        _arc(4, 5, 40.0, element="way/4", passage=Passage.UNDERPASS),
        _arc(5, 6, 10.0, Movement.STAIRS, element="way/5", incline=Incline.UP),
    )

    steps = walk_steps(path, lifts=frozenset(), tracks_at=NO_TRACKS)

    assert steps == (
        WalkStep(StepKind.STAIRS, 15.0, incline=Incline.DOWN),
        WalkStep(StepKind.WALK, 40.0, passage=Passage.UNDERPASS),
        WalkStep(StepKind.STAIRS, 10.0, incline=Incline.UP),
    )


def test_walks_along_a_platform_name_its_tracks() -> None:
    tracks = {1: ("3", "4"), 2: ("3", "4"), 3: ("4",)}
    path = _path(_arc(1, 2, 60.0), _arc(2, 3, 20.0), _arc(3, 4, 30.0))

    steps = walk_steps(path, lifts=frozenset(), tracks_at=tracks)

    assert steps == (
        WalkStep(StepKind.WALK, 60.0, tracks=("3", "4")),
        WalkStep(StepKind.WALK, 20.0, tracks=("4",)),
        WalkStep(StepKind.WALK, 30.0),
    )


def test_stairs_whose_flights_disagree_have_no_direction() -> None:
    path = _path(
        _arc(1, 2, 5.0, Movement.STAIRS, incline=Incline.UP),
        _arc(2, 3, 5.0, Movement.STAIRS, incline=Incline.DOWN),
    )

    assert walk_steps(path, lifts=frozenset(), tracks_at=NO_TRACKS) == (
        WalkStep(StepKind.STAIRS, 10.0),
    )


def test_a_lift_is_taken_between_walkways_not_passed_along_one() -> None:
    taken = _path(_arc(1, 2, 20.0, element="way/1"), _arc(2, 3, 20.0, element="way/2"))
    passed = _path(_arc(1, 2, 20.0, element="way/1"), _arc(2, 3, 20.0, element="way/1"))

    assert [step.kind for step in walk_steps(taken, lifts=frozenset({2}), tracks_at={})] == [
        StepKind.WALK,
        StepKind.LIFT,
        StepKind.WALK,
    ]
    assert walk_steps(passed, lifts=frozenset({2}), tracks_at={}) == (
        WalkStep(StepKind.WALK, 40.0),
    )


def test_a_lift_at_an_end_is_taken_unless_the_walk_goes_on_along_the_platform() -> None:
    leaving = _path(_arc(1, 2, 30.0))
    along = _path(_arc(1, 2, 30.0))
    platform = {1: ("1",), 2: ("1",)}

    assert [
        step.kind for step in walk_steps(leaving, lifts=frozenset({1}), tracks_at={1: ("1",)})
    ] == [
        StepKind.LIFT,
        StepKind.WALK,
    ]
    assert walk_steps(along, lifts=frozenset({1}), tracks_at=platform) == (
        WalkStep(StepKind.WALK, 30.0, tracks=("1",)),
    )


def test_a_walk_of_no_arc_has_no_step() -> None:
    assert walk_steps(Path(nodes=(7,), arcs=()), lifts=frozenset({7}), tracks_at={}) == ()


def test_a_short_walk_alone_stays_a_step() -> None:
    path = _path(_arc(1, 2, 4.0))

    assert walk_steps(path, lifts=frozenset(), tracks_at={}) == (WalkStep(StepKind.WALK, 4.0),)


def test_a_short_walk_between_non_walks_joins_the_next_step() -> None:
    path = _path(
        _arc(1, 2, 12.0, Movement.ESCALATOR, incline=Incline.UP),
        _arc(2, 3, 3.0),
        _arc(3, 4, 6.0, Movement.STAIRS, incline=Incline.UP),
    )

    assert walk_steps(path, lifts=frozenset(), tracks_at={}) == (
        WalkStep(StepKind.ESCALATOR, 12.0, incline=Incline.UP),
        WalkStep(StepKind.STAIRS, 9.0, incline=Incline.UP),
    )


ELEMENTS = st.sampled_from([None, "way/1", "way/2", "way/3"])
ARCS = st.tuples(
    st.floats(min_value=0, max_value=200),
    st.sampled_from(list(Movement)),
    ELEMENTS,
    st.sampled_from([None, *Incline]),
    st.sampled_from([None, *Passage]),
)


@st.composite
def _walks(draw: st.DrawFn) -> tuple[Path, frozenset[int], dict[int, tuple[str, ...]]]:
    described = draw(st.lists(ARCS, min_size=1, max_size=25))
    arcs = tuple(
        _arc(index, index + 1, length, movement, element=element, incline=incline, passage=passage)
        for index, (length, movement, element, incline, passage) in enumerate(described)
    )
    nodes = range(len(arcs) + 1)
    lifts = frozenset(draw(st.sets(st.sampled_from(nodes))))
    tracks = draw(
        st.dictionaries(st.sampled_from(nodes), st.sampled_from([("1",), ("1", "2"), ("2",)]))
    )
    return _path(*arcs), lifts, tracks


@given(_walks())
def test_steps_add_up_to_the_walk_and_each_means_something(
    walk: tuple[Path, frozenset[int], dict[int, tuple[str, ...]]],
) -> None:
    path, lifts, tracks = walk

    steps = walk_steps(path, lifts=lifts, tracks_at=tracks)

    assert math.isclose(sum(step.length_m for step in steps), path.length_m, abs_tol=1e-6)
    assert sum(step.kind is StepKind.LIFT for step in steps) <= len(set(path.nodes) & lifts)
    stepped = {step.kind for step in steps} & {StepKind.STAIRS, StepKind.ESCALATOR}
    assert stepped <= {StepKind(arc.movement.value) for arc in path.arcs}
    for before, after in itertools.pairwise(steps):
        assert (
            before.kind is not after.kind
            or before.kind is StepKind.LIFT
            or (
                before.kind is StepKind.WALK
                and (before.passage, before.tracks) != (after.passage, after.tracks)
            )
        ), "neighbours travelled the same way are one step"
    if len(steps) > 1:
        assert all(step.length_m >= SHORT_WALK_M for step in steps if step.kind is StepKind.WALK), (
            "short walks are links, not steps"
        )
