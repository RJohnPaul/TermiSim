"""RGB color and ANSI truecolor escape generation.

Colors are immutable value types. They know how to emit the ``38;2`` (foreground)
and ``48;2`` (background) 24-bit SGR sequences, and how to blend — which the
sub-cell backends use when several lit sub-pixels collapse into one cell color.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

from termsim.math import clamp


def _channel(value: int) -> int:
    """Clamp a raw channel value into the valid 0-255 byte range."""
    return int(clamp(value, 0, 255))


@dataclass(frozen=True, slots=True)
class Color:
    """An immutable 24-bit RGB color."""

    r: int
    g: int
    b: int

    @classmethod
    def from_hex(cls, value: str) -> Color:
        """Build from ``"#rrggbb"`` or ``"rrggbb"``."""
        text = value.lstrip("#")
        if len(text) != 6:
            raise ValueError(f"expected a 6-digit hex color, got {value!r}")
        return cls(int(text[0:2], 16), int(text[2:4], 16), int(text[4:6], 16))

    def fg_sequence(self) -> str:
        """The SGR escape that sets this color as the foreground."""
        return f"\x1b[38;2;{self.r};{self.g};{self.b}m"

    def bg_sequence(self) -> str:
        """The SGR escape that sets this color as the background."""
        return f"\x1b[48;2;{self.r};{self.g};{self.b}m"

    def blend(self, other: Color, t: float) -> Color:
        """Linear blend toward ``other`` by ``t`` in ``[0, 1]``."""
        return Color(
            _channel(round(self.r + (other.r - self.r) * t)),
            _channel(round(self.g + (other.g - self.g) * t)),
            _channel(round(self.b + (other.b - self.b) * t)),
        )

    def scaled(self, factor: float) -> Color:
        """Multiply each channel by ``factor`` (e.g. for lighting falloff)."""
        return Color(
            _channel(round(self.r * factor)),
            _channel(round(self.g * factor)),
            _channel(round(self.b * factor)),
        )


def average_color(colors: Iterable[Color | None]) -> Color | None:
    """Average the non-``None`` colors, or return ``None`` if there are none."""
    r = g = b = 0
    count = 0
    for color in colors:
        if color is None:
            continue
        r += color.r
        g += color.g
        b += color.b
        count += 1
    if count == 0:
        return None
    return Color(r // count, g // count, b // count)


# A small, convenient palette (not exhaustive — users build their own).
WHITE = Color(255, 255, 255)
BLACK = Color(0, 0, 0)
RED = Color(255, 64, 64)
GREEN = Color(64, 255, 96)
BLUE = Color(72, 132, 255)
YELLOW = Color(255, 214, 64)
CYAN = Color(64, 224, 255)
MAGENTA = Color(224, 96, 255)
ORANGE = Color(255, 150, 56)
GRAY = Color(128, 128, 128)

#: Standard SGR reset (all attributes off).
RESET = "\x1b[0m"

__all__ = [
    "BLACK",
    "BLUE",
    "CYAN",
    "GRAY",
    "GREEN",
    "MAGENTA",
    "ORANGE",
    "RED",
    "RESET",
    "WHITE",
    "YELLOW",
    "Color",
    "average_color",
]
