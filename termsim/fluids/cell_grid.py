"""Cellular fluid / powder simulation (a "falling sand" automaton).

A dense grid of material cells updated by local rules: sand falls and piles,
water falls and spreads to level out, smoke rises and dissipates, walls block
everything. Sand is denser than water, so it sinks through it.

The update is deterministic given an :class:`~termsim.math.Rng`: per-frame
left/right bias and smoke dissipation are the only random inputs, and a
``moved`` bitmap ensures each cell is updated at most once per step.
"""

from __future__ import annotations

from enum import IntEnum

from termsim.math import Rng


class Material(IntEnum):
    """Cell contents (stored as bytes in the grid)."""

    EMPTY = 0
    WALL = 1
    SAND = 2
    WATER = 3
    SMOKE = 4


# What each mover may displace (move into).
_SAND_PASSABLE = frozenset({Material.EMPTY, Material.WATER, Material.SMOKE})
_WATER_PASSABLE = frozenset({Material.EMPTY, Material.SMOKE})
_SMOKE_PASSABLE = frozenset({Material.EMPTY})
_SMOKE_DISSIPATE = 0.02


class CellGrid:
    """A 2D grid of :class:`Material` cells with a falling-sand update rule."""

    __slots__ = ("_cells", "_frame", "height", "width")

    def __init__(self, width: int, height: int) -> None:
        if width <= 0 or height <= 0:
            raise ValueError("grid dimensions must be positive")
        self.width = width
        self.height = height
        self._cells = bytearray(width * height)  # all EMPTY (0)
        self._frame = 0

    def _index(self, x: int, y: int) -> int:
        return y * self.width + x

    def in_bounds(self, x: int, y: int) -> bool:
        """True if ``(x, y)`` is inside the grid."""
        return 0 <= x < self.width and 0 <= y < self.height

    def get(self, x: int, y: int) -> Material:
        """Material at ``(x, y)``."""
        return Material(self._cells[self._index(x, y)])

    def set(self, x: int, y: int, material: Material) -> None:
        """Set the material at ``(x, y)`` (ignored if out of bounds)."""
        if self.in_bounds(x, y):
            self._cells[self._index(x, y)] = int(material)

    def fill_rect(
        self, x: int, y: int, width: int, height: int, material: Material
    ) -> None:
        """Fill an axis-aligned rectangle with ``material``."""
        for ry in range(y, y + height):
            for rx in range(x, x + width):
                self.set(rx, ry, material)

    def count(self, material: Material) -> int:
        """Number of cells holding ``material``."""
        target = int(material)
        return sum(1 for c in self._cells if c == target)

    def step(self, rng: Rng) -> None:
        """Advance the automaton one tick."""
        moved = bytearray(len(self._cells))
        for y in range(self.height - 1, -1, -1):
            left_to_right = (y + self._frame) % 2 == 0
            xs = range(self.width) if left_to_right else range(self.width - 1, -1, -1)
            for x in xs:
                index = self._index(x, y)
                if moved[index]:
                    continue
                material = self._cells[index]
                if material == Material.SAND:
                    self._fall(x, y, moved, rng, _SAND_PASSABLE)
                elif material == Material.WATER:
                    self._flow(x, y, moved, rng, _WATER_PASSABLE)
                elif material == Material.SMOKE:
                    self._rise(x, y, moved, rng)
        self._frame += 1

    def _try_move(
        self,
        src: int,
        tx: int,
        ty: int,
        moved: bytearray,
        passable: frozenset[Material],
    ) -> bool:
        if not self.in_bounds(tx, ty):
            return False
        dst = self._index(tx, ty)
        if moved[dst]:
            return False
        if self._cells[dst] in passable:
            self._cells[src], self._cells[dst] = self._cells[dst], self._cells[src]
            moved[src] = 1
            moved[dst] = 1
            return True
        return False

    def _fall(
        self, x: int, y: int, moved: bytearray, rng: Rng, passable: frozenset[Material]
    ) -> None:
        src = self._index(x, y)
        if self._try_move(src, x, y + 1, moved, passable):
            return
        bias = -1 if rng.next_u64() & 1 else 1
        if self._try_move(src, x + bias, y + 1, moved, passable):
            return
        self._try_move(src, x - bias, y + 1, moved, passable)

    def _flow(
        self, x: int, y: int, moved: bytearray, rng: Rng, passable: frozenset[Material]
    ) -> None:
        src = self._index(x, y)
        if self._try_move(src, x, y + 1, moved, passable):
            return
        bias = -1 if rng.next_u64() & 1 else 1
        if self._try_move(src, x + bias, y + 1, moved, passable):
            return
        if self._try_move(src, x - bias, y + 1, moved, passable):
            return
        if self._try_move(src, x + bias, y, moved, passable):
            return
        self._try_move(src, x - bias, y, moved, passable)

    def _rise(self, x: int, y: int, moved: bytearray, rng: Rng) -> None:
        src = self._index(x, y)
        if rng.random() < _SMOKE_DISSIPATE:
            self._cells[src] = int(Material.EMPTY)
            moved[src] = 1
            return
        if self._try_move(src, x, y - 1, moved, _SMOKE_PASSABLE):
            return
        bias = -1 if rng.next_u64() & 1 else 1
        if self._try_move(src, x + bias, y - 1, moved, _SMOKE_PASSABLE):
            return
        self._try_move(src, x - bias, y - 1, moved, _SMOKE_PASSABLE)


__all__ = ["CellGrid", "Material"]
