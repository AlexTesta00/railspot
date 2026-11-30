"""Design tokens: their format, their contrasts and the generated CSS (ADR-0022)."""

import json
from pathlib import Path

import pytest
from hypothesis import given
from hypothesis import strategies as st

from railspot_tools.design_tokens import (
    CONTRAST_EXTENSION,
    Rgb,
    TokenError,
    contrast,
    contrasts,
    luminance,
    main,
    render_css,
    tokens_of,
)

CHANNELS = st.floats(min_value=0, max_value=1)
COLOURS = st.builds(Rgb, CHANNELS, CHANNELS, CHANNELS)
BLACK = Rgb(0, 0, 0)
WHITE = Rgb(1, 1, 1)
MAX_CONTRAST = 21


def _color(hex_value: str) -> dict[str, object]:
    digits = hex_value.removeprefix("#")
    components = [int(digits[index : index + 2], 16) / 255 for index in (0, 2, 4)]
    return {"colorSpace": "srgb", "components": components, "hex": hex_value}


def _pairs(*pairs: dict[str, object]) -> dict[str, object]:
    return {"$extensions": {CONTRAST_EXTENSION: list(pairs)}}


def test_the_repository_tokens_meet_their_contrasts_and_the_css_is_current() -> None:
    assert main([]) == 0, "run pnpm tokens:generate after changing tokens.json"


@given(COLOURS, COLOURS)
def test_contrast_is_symmetric_and_bounded(first: Rgb, second: Rgb) -> None:
    ratio = contrast(first, second)

    assert ratio == pytest.approx(contrast(second, first))
    assert 1 <= ratio <= MAX_CONTRAST + 1e-9


@given(COLOURS)
def test_a_colour_has_no_contrast_with_itself(color: Rgb) -> None:
    assert contrast(color, color) == pytest.approx(1)


def test_black_on_white_is_the_largest_contrast() -> None:
    assert contrast(BLACK, WHITE) == pytest.approx(MAX_CONTRAST)


@given(COLOURS, CHANNELS)
def test_more_light_in_a_channel_never_lowers_the_luminance(color: Rgb, light: float) -> None:
    brighter = Rgb(max(color.red, light), max(color.green, light), max(color.blue, light))

    assert luminance(brighter) >= luminance(color)


def test_types_are_inherited_and_values_rendered_as_css() -> None:
    document = {
        "color": {"$type": "color", "night": {"$value": _color("#0b2545")}},
        "font": {
            "family": {
                "$type": "fontFamily",
                "sans": {"$value": ["Atkinson Hyperlegible Next", "system-ui"]},
                "mono": {"$value": "Atkinson Hyperlegible Mono"},
            },
            "weight": {"bold": {"$type": "fontWeight", "$value": 700}},
        },
        "space": {
            "$type": "dimension",
            "4": {"$value": {"value": 1, "unit": "rem"}},
            "hair": {"$value": {"value": 0.5, "unit": "px"}},
        },
        "line": {"tight": {"$type": "number", "$value": 1.15}},
    }

    css = render_css(tokens_of(document))

    assert css.startswith("/* Generated from tokens.json")
    assert "  --rs-color-night: #0b2545;\n" in css
    assert '  --rs-font-family-sans: "Atkinson Hyperlegible Next", system-ui;\n' in css
    assert '  --rs-font-family-mono: "Atkinson Hyperlegible Mono";\n' in css
    assert "  --rs-font-weight-bold: 700;\n" in css
    assert "  --rs-space-4: 1rem;\n" in css
    assert "  --rs-space-hair: 0.5px;\n" in css
    assert "  --rs-line-tight: 1.15;\n" in css


@pytest.mark.parametrize(
    ("document", "message"),
    [
        ({"color": {"night": {"$value": _color("#0b2545")}}}, r"missing \$type"),
        ({"color": {"$type": "color", "Night": {"$value": _color("#0b2545")}}}, "lower-case"),
        ({"color": {"$type": "color", "night": "#0b2545"}}, "must be an object"),
        ({"color": {"$type": "color", "night": {"$value": "#0b2545"}}}, "srgb"),
        (
            {
                "color": {
                    "$type": "color",
                    "night": {"$value": _color("#0b2545") | {"hex": "#0b2546"}},
                }
            },
            "do not give",
        ),
        (
            {
                "color": {
                    "$type": "color",
                    "night": {"$value": _color("#0b2545") | {"hex": "#0B2545"}},
                }
            },
            "lower case",
        ),
        (
            {"color": {"$type": "color", "night": {"$value": _color("#0b2545") | {"alpha": 0.5}}}},
            "translucent",
        ),
        (
            {
                "color": {
                    "$type": "color",
                    "night": {"$value": _color("#0b2545") | {"components": [0, 2, 0]}},
                }
            },
            "three components",
        ),
        (
            {"size": {"$type": "dimension", "gap": {"$value": {"value": 1, "unit": "em"}}}},
            "px or rem",
        ),
        (
            {"size": {"$type": "dimension", "gap": {"$value": {"value": True, "unit": "px"}}}},
            "px or rem",
        ),
        ({"font": {"$type": "fontFamily", "sans": {"$value": []}}}, "list of names"),
        ({"font": {"$type": "fontWeight", "bold": {"$value": 1200}}}, "integer from 1 to 1000"),
        ({"line": {"$type": "number", "tight": {"$value": "1.15"}}}, "holds a number"),
        ({"line": {"$type": "number", "tight": {"$value": True}}}, "holds a number"),
    ],
)
def test_tokens_outside_the_format_are_refused(document: dict[str, object], message: str) -> None:
    with pytest.raises(TokenError, match=message):
        tokens_of(document)


def test_contrast_pairs_name_colour_tokens() -> None:
    colours = {
        "color": {
            "$type": "color",
            "ink": {"$value": _color("#14213d")},
            "paper": {"$value": _color("#ffffff")},
        },
        "space": {"$type": "dimension", "4": {"$value": {"value": 1, "unit": "rem"}}},
    }
    document = colours | _pairs(
        {"foreground": "{color.ink}", "background": "{color.paper}", "minimum": 4.5}
    )

    [result] = contrasts(document, tokens_of(document))

    assert result.passes
    assert result.ratio == pytest.approx(15.97, abs=0.01)
    broken_pairs: tuple[dict[str, object], ...] = (
        {"foreground": "{color.missing}", "background": "{color.paper}", "minimum": 4.5},
        {"foreground": "{space.4}", "background": "{color.paper}", "minimum": 4.5},
        {"foreground": "color.ink", "background": "{color.paper}", "minimum": 4.5},
        {"foreground": "{color.ink}", "background": "{color.paper}"},
    )
    for broken in broken_pairs:
        with pytest.raises(TokenError, match=r"pair|colour token"):
            contrasts(colours | _pairs(broken), tokens_of(colours))


def _files(tmp_path: Path, document: dict[str, object]) -> tuple[list[str], Path]:
    tokens = tmp_path / "tokens.json"
    tokens.write_text(json.dumps(document), encoding="utf-8")
    css = tmp_path / "tokens.css"
    return ["--tokens", str(tokens), "--css", str(css)], css


def test_the_command_writes_the_css_then_finds_it_current(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    paths, css = _files(
        tmp_path, {"color": {"$type": "color", "ink": {"$value": _color("#14213d")}}}
    )

    assert main(paths) == 1, "no CSS yet"
    assert "out of date" in capsys.readouterr().err
    assert main(["--write", *paths]) == 0
    assert main(paths) == 0
    css.write_text(css.read_text(encoding="utf-8") + "/* edited */\n", encoding="utf-8")
    assert main(paths) == 1, "edited by hand"


def test_the_command_reports_low_contrasts_and_broken_files(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    low = {
        "color": {
            "$type": "color",
            "a": {"$value": _color("#777777")},
            "b": {"$value": _color("#888888")},
        }
    } | _pairs({"foreground": "{color.a}", "background": "{color.b}", "minimum": 4.5})
    paths, _ = _files(tmp_path, low)

    assert main(["--write", *paths]) == 1
    assert "below 4.5" in capsys.readouterr().err

    Path(paths[1]).write_text("{not json", encoding="utf-8")
    assert main(paths) == 1
    assert "Design tokens:" in capsys.readouterr().err
