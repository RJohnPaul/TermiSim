"""Sub-cell raster backends.

Each backend packs a small block of monochrome sub-pixels (drawn on a
:class:`~termsim.renderer.canvas.Canvas`) into a single :class:`Cell`, trading
glyph repertoire for apparent resolution:

======== ============= =======================================
backend  block (w x h) gain over plain ASCII
======== ============= =======================================
ascii    1 x 1         baseline
halfblock 1 x 2        2x vertical (per-subpixel color via fg/bg)
quadrant 2 x 2         4x
braille  2 x 4         8x
======== ============= =======================================

A block is passed as two equal-length, row-major sequences: ``bits`` (lit flags)
and ``colors`` (per-subpixel color or ``None``), with index ``row * width + col``.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Protocol, runtime_checkable

from .cell import Cell
from .color import Color, average_color


@runtime_checkable
class Backend(Protocol):
    """Converts a block of sub-pixels into one terminal cell."""

    name: str
    pixel_width: int
    pixel_height: int

    def render_cell(
        self, bits: Sequence[bool], colors: Sequence[Color | None]
    ) -> Cell: ...


class AsciiBackend:
    """Universal 1x1 fallback using a single on-glyph."""

    name = "ascii"
    pixel_width = 1
    pixel_height = 1

    def __init__(self, on_glyph: str = "#") -> None:
        self.on_glyph = on_glyph

    def render_cell(self, bits: Sequence[bool], colors: Sequence[Color | None]) -> Cell:
        if bits[0]:
            return Cell(self.on_glyph, fg=colors[0])
        return Cell()


class HalfBlockBackend:
    """1x2 vertical pair using upper/lower half blocks with per-pixel color."""

    name = "halfblock"
    pixel_width = 1
    pixel_height = 2

    def render_cell(self, bits: Sequence[bool], colors: Sequence[Color | None]) -> Cell:
        top, bottom = bits[0], bits[1]
        top_color = colors[0]
        bottom_color = colors[1]
        if top and bottom:
            return Cell("▀", fg=top_color, bg=bottom_color)  # ▀
        if top:
            return Cell("▀", fg=top_color)  # ▀
        if bottom:
            return Cell("▄", fg=bottom_color)  # ▄
        return Cell()


# Quadrant glyphs indexed by a 4-bit mask: TL=1, TR=2, BL=4, BR=8.
_QUADRANTS = (
    " ",
    "▘",  # ▘ TL
    "▝",  # ▝ TR
    "▀",  # ▀ TL+TR
    "▖",  # ▖ BL
    "▌",  # ▌ TL+BL
    "▞",  # ▞ TR+BL
    "▛",  # ▛ TL+TR+BL
    "▗",  # ▗ BR
    "▚",  # ▚ TL+BR
    "▐",  # ▐ TR+BR
    "▜",  # ▜ TL+TR+BR
    "▄",  # ▄ BL+BR
    "▙",  # ▙ TL+BL+BR
    "▟",  # ▟ TR+BL+BR
    "█",  # █ all
)


class QuadrantBackend:
    """2x2 block using quadrant glyphs with a single averaged color."""

    name = "quadrant"
    pixel_width = 2
    pixel_height = 2

    def render_cell(self, bits: Sequence[bool], colors: Sequence[Color | None]) -> Cell:
        mask = 0
        if bits[0]:
            mask |= 1  # TL
        if bits[1]:
            mask |= 2  # TR
        if bits[2]:
            mask |= 4  # BL
        if bits[3]:
            mask |= 8  # BR
        glyph = _QUADRANTS[mask]
        if mask == 0:
            return Cell()
        return Cell(glyph, fg=average_color(colors))


# Braille dot bit values per (col, row) within the 2x4 block.
_BRAILLE_BITS = (
    (0x01, 0x02, 0x04, 0x40),  # col 0: rows 0..3
    (0x08, 0x10, 0x20, 0x80),  # col 1: rows 0..3
)
_BRAILLE_BASE = 0x2800


class BrailleBackend:
    """2x4 block using Unicode braille patterns — the densest backend."""

    name = "braille"
    pixel_width = 2
    pixel_height = 4

    def render_cell(self, bits: Sequence[bool], colors: Sequence[Color | None]) -> Cell:
        pattern = 0
        for row in range(4):
            for col in range(2):
                if bits[row * 2 + col]:
                    pattern |= _BRAILLE_BITS[col][row]
        if pattern == 0:
            return Cell()
        return Cell(chr(_BRAILLE_BASE + pattern), fg=average_color(colors))


#: Backends keyed by name, ordered loosely from densest to fallback.
BACKENDS: dict[str, type[Backend]] = {
    "braille": BrailleBackend,
    "quadrant": QuadrantBackend,
    "halfblock": HalfBlockBackend,
    "ascii": AsciiBackend,
}

__all__ = [
    "BACKENDS",
    "AsciiBackend",
    "Backend",
    "BrailleBackend",
    "HalfBlockBackend",
    "QuadrantBackend",
]
