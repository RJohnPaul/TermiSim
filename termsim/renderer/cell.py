"""A single terminal cell: a glyph plus optional foreground/background color.

``Cell`` equality is what the diffing renderer uses to decide whether a cell
changed between frames, so it must compare glyph *and* both colors.
"""

from __future__ import annotations

from dataclasses import dataclass

from .color import Color

#: The glyph used by an empty cell.
EMPTY_GLYPH = " "


@dataclass(slots=True)
class Cell:
    """One character cell of a :class:`~termsim.renderer.surface.Surface`."""

    char: str = EMPTY_GLYPH
    fg: Color | None = None
    bg: Color | None = None

    def is_empty(self) -> bool:
        """True if this cell is a blank space with no background."""
        return self.char == EMPTY_GLYPH and self.bg is None

    def copy(self) -> Cell:
        """Return an independent copy (colors are immutable, so shared safely)."""
        return Cell(self.char, self.fg, self.bg)


__all__ = ["EMPTY_GLYPH", "Cell"]
