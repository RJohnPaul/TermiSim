"""Rendering pipeline (Layer 2, core).

Decoupled from the simulation: subsystems draw onto a :class:`Canvas` (in
sub-pixel space) or directly onto a :class:`Surface` (cells), and the
:class:`TerminalRenderer` diffs successive surfaces to emit the minimal terminal
update. The densest backend the terminal supports is chosen by
:func:`detect_backend`.

Typical use::

    from termsim.renderer import Canvas, TerminalRenderer, detect_backend

    backend = detect_backend()
    canvas = Canvas(cols=80, rows=24, backend=backend)
    canvas.draw_circle(40, 40, 20, color=Color(120, 200, 255))
    renderer.present(canvas.compose())
"""

from __future__ import annotations

from .backends import (
    BACKENDS,
    AsciiBackend,
    Backend,
    BrailleBackend,
    HalfBlockBackend,
    QuadrantBackend,
)
from .canvas import Canvas
from .capabilities import detect_backend
from .cell import Cell
from .color import (
    BLACK,
    BLUE,
    CYAN,
    GRAY,
    GREEN,
    MAGENTA,
    ORANGE,
    RED,
    RESET,
    WHITE,
    YELLOW,
    Color,
    average_color,
)
from .surface import Surface
from .terminal import TerminalRenderer

__all__ = [
    "BACKENDS",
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
    "AsciiBackend",
    "Backend",
    "BrailleBackend",
    "Canvas",
    "Cell",
    "Color",
    "HalfBlockBackend",
    "QuadrantBackend",
    "Surface",
    "TerminalRenderer",
    "average_color",
    "detect_backend",
]
