"""Check the design tokens of RailSpot and generate their CSS custom properties (ADR-0022).

The tokens live in ``packages/design-tokens/tokens.json``, in the format of the W3C Design Tokens
Community Group (version 2025.10): nested groups of tokens, each with a ``$value`` and a ``$type``
of its own or inherited from the nearest group that declares one. RailSpot uses five types:
``color`` (sRGB components in [0, 1] with their ``hex``), ``dimension`` (``px`` or ``rem``),
``fontFamily``, ``fontWeight`` and ``number``.

``packages/design-tokens/tokens.css`` is generated from them, one custom property per token, named
``--rs-`` followed by the token's path joined with ``-``. Without arguments the command checks the
tokens, their contrasts and that the CSS file is current; ``--write`` regenerates the CSS
(``pnpm tokens:generate``).

Contrast follows WCAG 2.2 (success criteria 1.4.3 and 1.4.11): each sRGB channel ``c`` in [0, 1]
is linearised as ``c / 12.92`` when ``c <= 0.04045`` and ``((c + 0.055) / 1.055) ** 2.4``
otherwise (IEC 61966-2-1; WCAG writes the threshold 0.03928, which changes no 8-bit colour); the
relative luminance is ``L = 0.2126 R + 0.7152 G + 0.0722 B``; the contrast of two colours is
``(L1 + 0.05) / (L2 + 0.05)`` with ``L1`` the lighter, from 1 to 21. The pairs to check are listed
under ``$extensions["org.railspot.contrast"]``, each a foreground and a background named by
reference (``{color.ink}``) with the minimum ratio it needs: 4.5 for text, 3 for large text and
for the parts of controls.
"""

import argparse
import json
import math
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any
lazy from collections.abc import Mapping, Sequence

REPOSITORY = Path(__file__).resolve().parents[3]
TOKENS_FILE = REPOSITORY / "packages" / "design-tokens" / "tokens.json"
CSS_FILE = REPOSITORY / "packages" / "design-tokens" / "tokens.css"
CONTRAST_EXTENSION = "org.railspot.contrast"
PREFIX = "--rs-"
SEGMENT = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
REFERENCE = re.compile(r"\{([a-z0-9-]+(?:\.[a-z0-9-]+)*)\}")
HEX = re.compile(r"#[0-9a-f]{6}")
UNITS = frozenset({"px", "rem"})
GENERIC_FAMILIES = frozenset(
    {"serif", "sans-serif", "monospace", "cursive", "fantasy", "system-ui", "ui-monospace"}
)
MAX_FONT_WEIGHT = 1000
MAX_CHANNEL = 255
HEADER = (
    "/* Generated from tokens.json by `pnpm tokens:generate` (railspot_tools.design_tokens): "
    "do not edit. */"
)


class TokenError(ValueError):
    """The token file does not follow the format RailSpot uses."""


@dataclass(frozen=True, slots=True)
class Rgb:
    """An sRGB colour, each channel in [0, 1]."""

    red: float
    green: float
    blue: float


@dataclass(frozen=True, slots=True)
class Token:
    """One design token: where it is, its type and its value as CSS."""

    path: tuple[str, ...]
    type: str
    css: str
    color: Rgb | None = None

    @property
    def reference(self) -> str:
        """The token's dotted path, as a reference names it."""
        return ".".join(self.path)

    @property
    def property(self) -> str:
        """The name of the token's CSS custom property."""
        return PREFIX + "-".join(self.path)


@dataclass(frozen=True, slots=True)
class ContrastResult:
    """A checked pair of colours."""

    foreground: str
    background: str
    ratio: float
    minimum: float

    @property
    def passes(self) -> bool:
        """Whether the pair reaches its minimum ratio."""
        return self.ratio >= self.minimum


def channel(value: float) -> float:
    """The linear-light value of an sRGB channel in [0, 1]."""
    if value <= 0.04045:  # noqa: PLR2004 # The sRGB transfer function's own breakpoint.
        return value / 12.92
    return math.pow((value + 0.055) / 1.055, 2.4)


def luminance(color: Rgb) -> float:
    """The WCAG relative luminance of a colour, from 0 (black) to 1 (white)."""
    return (
        0.2126 * channel(color.red) + 0.7152 * channel(color.green) + 0.0722 * channel(color.blue)
    )


def contrast(first: Rgb, second: Rgb) -> float:
    """The WCAG contrast ratio of two colours, from 1 to 21, whichever is lighter."""
    lighter, darker = sorted((luminance(first), luminance(second)), reverse=True)
    return (lighter + 0.05) / (darker + 0.05)


def tokens_of(document: Mapping[str, Any]) -> list[Token]:
    """Every token of a token document, in document order.

    Raises:
        TokenError: if a group or token does not follow the format.
    """
    found: list[Token] = []
    _collect(document, (), None, found)
    return found


def _collect(
    group: Mapping[str, Any], path: tuple[str, ...], inherited: str | None, found: list[Token]
) -> None:
    group_type = group.get("$type", inherited)
    for name, node in group.items():
        if name.startswith("$"):
            continue
        if SEGMENT.fullmatch(name) is None:
            message = f"{'.'.join((*path, name))}: names use lower-case letters, digits and '-'"
            raise TokenError(message)
        if not isinstance(node, dict):
            message = f"{'.'.join((*path, name))}: a group or a token must be an object"
            raise TokenError(message)
        child = (*path, name)
        if "$value" in node:
            found.append(_token(child, node.get("$type", group_type), node["$value"]))
        else:
            _collect(node, child, group_type, found)


def _token(path: tuple[str, ...], token_type: object, value: object) -> Token:
    where = ".".join(path)
    match token_type:
        case "color":
            color = _color(where, value)
            return Token(path, token_type, _hex(color), color)
        case "dimension":
            return Token(path, token_type, _dimension(where, value))
        case "fontFamily":
            return Token(path, token_type, _font_family(where, value))
        case "fontWeight":
            if not isinstance(value, int) or not 1 <= value <= MAX_FONT_WEIGHT:
                message = f"{where}: a font weight is an integer from 1 to 1000"
                raise TokenError(message)
            return Token(path, token_type, str(value))
        case "number":
            if isinstance(value, bool) or not isinstance(value, int | float):
                message = f"{where}: a number token holds a number"
                raise TokenError(message)
            return Token(path, token_type, _number(value))
        case _:
            message = f"{where}: unsupported or missing $type {token_type!r}"
            raise TokenError(message)


def _color(where: str, value: object) -> Rgb:
    """An sRGB colour whose components agree with its hex."""
    if not isinstance(value, dict) or value.get("colorSpace") != "srgb":
        message = f"{where}: a colour is an object in the srgb colour space"
        raise TokenError(message)
    components = value.get("components")
    if (
        not isinstance(components, list)
        or len(components) != 3  # noqa: PLR2004 # Red, green and blue.
        or not all(isinstance(c, int | float) and 0 <= c <= 1 for c in components)
    ):
        message = f"{where}: a colour has three components from 0 to 1"
        raise TokenError(message)
    if value.get("alpha", 1) != 1:
        message = f"{where}: translucent colours are not used"
        raise TokenError(message)
    color = Rgb(*(float(c) for c in components))
    hex_value = value.get("hex")
    if not isinstance(hex_value, str) or HEX.fullmatch(hex_value) is None:
        message = f"{where}: a colour states its hex as #rrggbb in lower case"
        raise TokenError(message)
    if hex_value != _hex(color):
        message = f"{where}: components {components} do not give {hex_value}"
        raise TokenError(message)
    return color


def _hex(color: Rgb) -> str:
    return "#" + "".join(
        f"{round(part * MAX_CHANNEL):02x}" for part in (color.red, color.green, color.blue)
    )


def _dimension(where: str, value: object) -> str:
    if (
        not isinstance(value, dict)
        or value.get("unit") not in UNITS
        or isinstance(value.get("value"), bool)
        or not isinstance(value.get("value"), int | float)
    ):
        message = f"{where}: a dimension is an object with a number and the unit px or rem"
        raise TokenError(message)
    return f"{_number(value['value'])}{value['unit']}"


def _font_family(where: str, value: object) -> str:
    names = [value] if isinstance(value, str) else value
    if not isinstance(names, list) or not names or not all(isinstance(n, str) for n in names):
        message = f"{where}: a font family is a name or a list of names"
        raise TokenError(message)
    return ", ".join(name if name in GENERIC_FAMILIES else f'"{name}"' for name in names)


def _number(value: float) -> str:
    """A number as CSS writes it: no trailing zeros."""
    if math.isfinite(value) and value == int(value):
        return str(int(value))
    return repr(value)


def contrasts(document: Mapping[str, Any], tokens: Sequence[Token]) -> list[ContrastResult]:
    """The contrast of every pair the document lists.

    Raises:
        TokenError: if a pair is malformed or names something that is not a colour token.
    """
    colors = {token.reference: token.color for token in tokens if token.color is not None}
    extensions = document.get("$extensions", {})
    pairs = extensions.get(CONTRAST_EXTENSION, []) if isinstance(extensions, dict) else []
    results = []
    for pair in pairs:
        if not isinstance(pair, dict) or not isinstance(pair.get("minimum"), int | float):
            message = f"{CONTRAST_EXTENSION}: each pair has a foreground, a background, a minimum"
            raise TokenError(message)
        foreground = _colour_named(pair.get("foreground"), colors)
        background = _colour_named(pair.get("background"), colors)
        results.append(
            ContrastResult(
                foreground=str(pair["foreground"]),
                background=str(pair["background"]),
                ratio=contrast(foreground, background),
                minimum=float(pair["minimum"]),
            )
        )
    return results


def _colour_named(reference: object, colors: Mapping[str, Rgb | None]) -> Rgb:
    match = REFERENCE.fullmatch(reference) if isinstance(reference, str) else None
    color = None if match is None else colors.get(match.group(1))
    if color is None:
        message = f"{CONTRAST_EXTENSION}: {reference!r} does not name a colour token"
        raise TokenError(message)
    return color


def render_css(tokens: Sequence[Token]) -> str:
    """The CSS custom properties of the tokens, on ``:root``."""
    lines = [HEADER, ":root {", *(f"  {token.property}: {token.css};" for token in tokens), "}"]
    return "\n".join(lines) + "\n"


def main(argv: Sequence[str] | None = None) -> int:
    """Check the tokens and the generated CSS, or regenerate the CSS with ``--write``."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--write", action="store_true", help="regenerate the CSS file")
    parser.add_argument("--tokens", type=Path, default=TOKENS_FILE, help=argparse.SUPPRESS)
    parser.add_argument("--css", type=Path, default=CSS_FILE, help=argparse.SUPPRESS)
    arguments = parser.parse_args(argv)
    try:
        document = json.loads(arguments.tokens.read_text(encoding="utf-8"))
        tokens = tokens_of(document)
        checked = contrasts(document, tokens)
    except (OSError, json.JSONDecodeError, TokenError) as error:
        sys.stderr.write(f"Design tokens: {error}\n")
        return 1
    failures = [result for result in checked if not result.passes]
    for result in failures:
        sys.stderr.write(
            f"Design tokens: {result.foreground} on {result.background} has a contrast of "
            f"{result.ratio:.2f}, below {result.minimum}\n"
        )
    css = render_css(tokens)
    if arguments.write:
        arguments.css.write_text(css, encoding="utf-8")
    elif not arguments.css.exists() or arguments.css.read_text(encoding="utf-8") != css:
        sys.stderr.write(
            f"Design tokens: {arguments.css.name} is out of date: run pnpm tokens:generate\n"
        )
        return 1
    if failures:
        return 1
    sys.stdout.write(f"Design tokens: {len(tokens)} tokens, {len(checked)} contrast pairs met\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
