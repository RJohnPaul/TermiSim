"""High-resolution drawing surface in sub-pixel space.

A ``Canvas`` is sized in cells but exposes a finer pixel grid whose density comes
from the chosen backend (e.g. braille gives a 2x4 pixel grid per cell). You draw
points, lines, and shapes in pixel coordinates, then :meth:`compose` collapses
the pixel grid into a :class:`~termsim.renderer.surface.Surface` of glyphs.

The bitmap rasterization (Bresenham line, midpoint circle) lives here so every
backend benefits from it for free.
"""

from __future__ import annotations

from collections.abc import Iterable

from .backends import Backend
from .cell import Cell
from .color import Color
from .surface import Surface


class Canvas:
    """A sub-pixel bitmap that composes into a cell surface via a backend."""

    __slots__ = (
        "_color",
        "_set",
        "backend",
        "cols",
        "pixel_height",
        "pixel_width",
        "rows",
    )

    def __init__(self, cols: int, rows: int, backend: Backend) -> None:
        if cols <= 0 or rows <= 0:
            raise ValueError("Canvas dimensions must be positive")
        self.backend = backend
        self.cols = cols
        self.rows = rows
        self.pixel_width = cols * backend.pixel_width
        self.pixel_height = rows * backend.pixel_height
        self._set = bytearray(self.pixel_width * self.pixel_height)
        self._color: list[Color | None] = [None] * (
            self.pixel_width * self.pixel_height
        )

    def in_bounds(self, x: int, y: int) -> bool:
        """True if pixel ``(x, y)`` lies on the canvas."""
        return 0 <= x < self.pixel_width and 0 <= y < self.pixel_height

    def clear(self) -> None:
        """Turn every pixel off and drop its color."""
        size = self.pixel_width * self.pixel_height
        self._set = bytearray(size)
        self._color = [None] * size

    def set_pixel(self, x: int, y: int, color: Color | None = None) -> None:
        """Light the pixel at ``(x, y)`` (clipped); optionally tint it."""
        if self.in_bounds(x, y):
            index = y * self.pixel_width + x
            self._set[index] = 1
            self._color[index] = color

    def clear_pixel(self, x: int, y: int) -> None:
        """Turn off the pixel at ``(x, y)`` (clipped)."""
        if self.in_bounds(x, y):
            index = y * self.pixel_width + x
            self._set[index] = 0
            self._color[index] = None

    def draw_line(
        self, x0: int, y0: int, x1: int, y1: int, color: Color | None = None
    ) -> None:
        """Draw a line with Bresenham's algorithm."""
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        while True:
            self.set_pixel(x0, y0, color)
            if x0 == x1 and y0 == y1:
                break
            err2 = 2 * err
            if err2 >= dy:
                err += dy
                x0 += sx
            if err2 <= dx:
                err += dx
                y0 += sy

    def draw_polyline(
        self, points: Iterable[tuple[int, int]], color: Color | None = None
    ) -> None:
        """Connect successive ``points`` with line segments."""
        previous: tuple[int, int] | None = None
        for point in points:
            if previous is not None:
                self.draw_line(previous[0], previous[1], point[0], point[1], color)
            previous = point

    def draw_circle(
        self,
        cx: int,
        cy: int,
        radius: int,
        color: Color | None = None,
        *,
        fill: bool = False,
    ) -> None:
        """Draw a circle (outline by default, solid if ``fill``)."""
        if fill:
            r_sq = radius * radius
            for y in range(-radius, radius + 1):
                for x in range(-radius, radius + 1):
                    if x * x + y * y <= r_sq:
                        self.set_pixel(cx + x, cy + y, color)
            return
        x = radius
        y = 0
        err = 1 - radius
        while x >= y:
            for sx, sy in (
                (x, y),
                (y, x),
                (-x, y),
                (-y, x),
                (-x, -y),
                (-y, -x),
                (x, -y),
                (y, -x),
            ):
                self.set_pixel(cx + sx, cy + sy, color)
            y += 1
            if err < 0:
                err += 2 * y + 1
            else:
                x -= 1
                err += 2 * (y - x) + 1

    def draw_rect(
        self,
        x: int,
        y: int,
        width: int,
        height: int,
        color: Color | None = None,
        *,
        fill: bool = False,
    ) -> None:
        """Draw a rectangle (outline by default, solid if ``fill``)."""
        if fill:
            for ry in range(y, y + height):
                for rx in range(x, x + width):
                    self.set_pixel(rx, ry, color)
            return
        for rx in range(x, x + width):
            self.set_pixel(rx, y, color)
            self.set_pixel(rx, y + height - 1, color)
        for ry in range(y, y + height):
            self.set_pixel(x, ry, color)
            self.set_pixel(x + width - 1, ry, color)

    def compose(self, surface: Surface | None = None) -> Surface:
        """Collapse the pixel grid into a cell surface using the backend."""
        fresh = surface is None
        if surface is None:
            surface = Surface(self.cols, self.rows)
        pw = self.backend.pixel_width
        ph = self.backend.pixel_height
        block_size = pw * ph
        pixel_set = self._set
        pixel_color = self._color
        stride = self.pixel_width
        render_cell = self.backend.render_cell
        for cr in range(self.rows):
            base_y = cr * ph
            for cc in range(self.cols):
                base_x = cc * pw
                # An all-off block always renders to a blank ``Cell()`` (true of
                # every backend), so a cheap scan of the bit buffer lets us skip
                # the per-pixel gather and ``render_cell`` for it — the common
                # case in sparse scenes. A fresh surface is already blank there;
                # a reused one must be cleared back to blank.
                empty = True
                for r in range(ph):
                    start = (base_y + r) * stride + base_x
                    if 1 in pixel_set[start : start + pw]:
                        empty = False
                        break
                if empty:
                    if not fresh:
                        surface.set(cc, cr, Cell())
                    continue
                bits: list[bool] = [False] * block_size
                colors: list[Color | None] = [None] * block_size
                for r in range(ph):
                    pixel_row = (base_y + r) * stride
                    for c in range(pw):
                        index = pixel_row + base_x + c
                        slot = r * pw + c
                        bits[slot] = pixel_set[index] == 1
                        colors[slot] = pixel_color[index]
                surface.set(cc, cr, render_cell(bits, colors))
        return surface


__all__ = ["Canvas"]
