"""Falling sand: the cellular fluid automaton rendered with braille.

Seeds sand, water, and walls into a :class:`CellGrid` sized to the braille
sub-pixel grid, runs the automaton, and prints the result. Sand piles, water
pools and levels, and sand sinks through water.

Run::

    python examples/falling_sand.py
"""

from __future__ import annotations

from termsim.fluids import CellGrid, Material, render_cell_grid
from termsim.math import Rng
from termsim.renderer import BrailleBackend, Canvas

COLS, ROWS = 60, 24


def main() -> None:
    backend = BrailleBackend()
    canvas = Canvas(COLS, ROWS, backend)
    grid = CellGrid(canvas.pixel_width, canvas.pixel_height)

    # A floor and two pillars to catch the falling material.
    grid.fill_rect(0, grid.height - 4, grid.width, 4, Material.WALL)
    grid.fill_rect(grid.width // 3, grid.height - 14, 2, 10, Material.WALL)
    grid.fill_rect(2 * grid.width // 3, grid.height - 14, 2, 10, Material.WALL)

    # A reservoir of water and a hopper of sand above it.
    grid.fill_rect(8, 2, grid.width - 16, 4, Material.WATER)
    grid.fill_rect(grid.width // 2 - 6, 0, 12, 2, Material.SAND)

    rng = Rng(seed=2024)
    for _ in range(grid.height * 3):
        grid.step(rng)

    render_cell_grid(grid, canvas)
    print(canvas.compose().to_text())
    print(
        f"\n{COLS}x{ROWS} cells — grid {grid.width}x{grid.height} | "
        f"sand={grid.count(Material.SAND)} water={grid.count(Material.WATER)}"
    )


if __name__ == "__main__":
    main()
