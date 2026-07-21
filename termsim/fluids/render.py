"""Render a :class:`CellGrid` onto a canvas.

Maps each non-empty material to a color and writes one pixel per cell at a pixel
offset on the canvas. Kept separate from the simulation so the grid has no
rendering dependency.
"""

from __future__ import annotations

from termsim.renderer import Canvas, Color

from .cell_grid import CellGrid, Material

#: Default material colors (``EMPTY`` is never drawn).
PALETTE: dict[Material, Color] = {
    Material.WALL: Color(90, 90, 100),
    Material.SAND: Color(225, 200, 120),
    Material.WATER: Color(60, 120, 230),
    Material.SMOKE: Color(150, 150, 160),
}


def render_cell_grid(
    grid: CellGrid,
    canvas: Canvas,
    origin_x: int = 0,
    origin_y: int = 0,
    palette: dict[Material, Color] | None = None,
) -> None:
    """Draw the grid's non-empty cells onto ``canvas`` at a pixel offset."""
    colors = palette if palette is not None else PALETTE
    for y in range(grid.height):
        for x in range(grid.width):
            material = grid.get(x, y)
            if material == Material.EMPTY:
                continue
            canvas.set_pixel(origin_x + x, origin_y + y, colors.get(material))


__all__ = ["PALETTE", "render_cell_grid"]
