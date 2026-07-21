"""Drawing a builder project at a point in time.

Shapes are rasterized in the canvas's sub-pixel space; text items are laid
down *after* :meth:`~termsim.renderer.canvas.Canvas.compose`, as whole glyphs
on the cell surface, since text is inherently cell-sized. The editor and the
player share these functions so what you build is exactly what plays back.
"""

from __future__ import annotations

from termsim.renderer import BrailleBackend, Canvas, Surface
from termsim.ui import draw_text

from .model import Item, ItemState, Project


def draw_shape(canvas: Canvas, item: Item, state: ItemState) -> None:
    """Rasterize one non-text item at ``state`` into ``canvas`` pixels."""
    x, y, size = round(state.x), round(state.y), max(1, round(state.size))
    if item.kind == "circle":
        canvas.draw_circle(x, y, size, state.color, fill=True)
    elif item.kind == "box":
        canvas.draw_rect(x - size, y - size, 2 * size, 2 * size, state.color, fill=True)


def draw_items(project: Project, time: float, canvas: Canvas) -> None:
    """Rasterize every shape item sampled at ``time`` into ``canvas``."""
    for item in project.items:
        if item.kind != "text" and item.keyframes:
            draw_shape(canvas, item, item.sample(time))


def overlay_text_items(
    project: Project, time: float, surface: Surface, canvas: Canvas
) -> None:
    """Write text items (centered on their position) onto the composed surface."""
    pw = canvas.backend.pixel_width
    ph = canvas.backend.pixel_height
    for item in project.items:
        if item.kind != "text" or not item.keyframes:
            continue
        state = item.sample(time)
        cx = round(state.x / pw - len(item.text) / 2)
        cy = round(state.y / ph)
        draw_text(surface, cx, cy, item.text, state.color)


def compose_frame(
    project: Project, time: float, canvas: Canvas | None = None
) -> Surface:
    """Render one complete frame of ``project`` at ``time`` to a fresh surface."""
    if canvas is None:
        canvas = Canvas(project.cols, project.rows, BrailleBackend())
    else:
        canvas.clear()
    draw_items(project, time, canvas)
    surface = canvas.compose()
    overlay_text_items(project, time, surface, canvas)
    return surface


__all__ = ["compose_frame", "draw_items", "draw_shape", "overlay_text_items"]
