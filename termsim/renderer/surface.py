"""A 2D grid of cells — the frame buffer the terminal renderer presents.

A ``Surface`` is plain mutable storage: subsystems (or a :class:`Canvas`) write
glyphs and colors into it, and the renderer diffs two surfaces to compute the
minimal terminal update. Double buffering is implemented by keeping two surfaces
and copying one into the other.
"""

from __future__ import annotations

from .cell import Cell
from .color import Color


class Surface:
    """A row-major grid of :class:`Cell` objects."""

    __slots__ = ("_cells", "height", "width")

    def __init__(self, width: int, height: int) -> None:
        if width <= 0 or height <= 0:
            raise ValueError("Surface dimensions must be positive")
        self.width = width
        self.height = height
        self._cells: list[Cell] = [Cell() for _ in range(width * height)]

    def in_bounds(self, x: int, y: int) -> bool:
        """True if ``(x, y)`` is a valid cell coordinate."""
        return 0 <= x < self.width and 0 <= y < self.height

    def get(self, x: int, y: int) -> Cell:
        """Return the cell at ``(x, y)`` (raises if out of bounds)."""
        if not self.in_bounds(x, y):
            raise IndexError(f"cell ({x}, {y}) out of bounds")
        return self._cells[y * self.width + x]

    def set(self, x: int, y: int, cell: Cell) -> None:
        """Write ``cell`` at ``(x, y)``; out-of-bounds writes are ignored."""
        if self.in_bounds(x, y):
            self._cells[y * self.width + x] = cell

    def set_char(
        self,
        x: int,
        y: int,
        char: str,
        fg: Color | None = None,
        bg: Color | None = None,
    ) -> None:
        """Convenience writer for a glyph with optional colors (clipped)."""
        if self.in_bounds(x, y):
            self._cells[y * self.width + x] = Cell(char, fg, bg)

    def clear(self, fill: Cell | None = None) -> None:
        """Reset every cell to a blank (or a copy of ``fill``)."""
        if fill is None:
            self._cells = [Cell() for _ in range(self.width * self.height)]
        else:
            self._cells = [fill.copy() for _ in range(self.width * self.height)]

    def row(self, y: int) -> list[Cell]:
        """Return the list of cells in row ``y`` (a view-like slice copy)."""
        start = y * self.width
        return self._cells[start : start + self.width]

    def blit(self, other: Surface, x: int, y: int) -> None:
        """Copy non-empty cells of ``other`` onto this surface at ``(x, y)``."""
        for oy in range(other.height):
            for ox in range(other.width):
                cell = other.get(ox, oy)
                if not cell.is_empty():
                    self.set(x + ox, y + oy, cell.copy())

    def copy_into(self, other: Surface) -> None:
        """Copy this surface's contents into ``other`` (same size required)."""
        if other.width != self.width or other.height != self.height:
            raise ValueError("copy_into requires matching dimensions")
        other._cells = [cell.copy() for cell in self._cells]

    def to_text(self) -> str:
        """Render glyphs only (no color) — handy for tests and debugging."""
        lines = ["".join(cell.char for cell in self.row(y)) for y in range(self.height)]
        return "\n".join(lines)


__all__ = ["Surface"]
