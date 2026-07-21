"""Double-buffered, diffing terminal renderer.

Holds the last presented frame (the "front" buffer) and, on each
:meth:`present`, compares it cell-by-cell against the new frame, emitting only
the cursor moves and SGR sequences needed for the cells that changed. A static
scene therefore costs almost nothing to re-present.

The renderer writes to any text stream, so it is fully headless-testable: pass a
``io.StringIO`` and assert on the emitted escape sequences.
"""

from __future__ import annotations

from typing import TextIO

from .cell import Cell
from .color import RESET, Color
from .surface import Surface

# ANSI control sequences.
_HIDE_CURSOR = "\x1b[?25l"
_SHOW_CURSOR = "\x1b[?25h"
_ENTER_ALT_SCREEN = "\x1b[?1049h"
_EXIT_ALT_SCREEN = "\x1b[?1049l"
_CLEAR_SCREEN = "\x1b[2J\x1b[H"


def _move_to(x: int, y: int) -> str:
    """Cursor-position escape (1-based rows/cols)."""
    return f"\x1b[{y + 1};{x + 1}H"


class TerminalRenderer:
    """Presents :class:`Surface` frames to a terminal with minimal output."""

    __slots__ = ("_front", "_started", "_stream", "height", "use_alt_screen", "width")

    def __init__(
        self,
        width: int,
        height: int,
        stream: TextIO,
        *,
        use_alt_screen: bool = True,
    ) -> None:
        self.width = width
        self.height = height
        self._stream = stream
        self.use_alt_screen = use_alt_screen
        self._front = Surface(width, height)
        self._started = False

    def start(self) -> None:
        """Enter the alternate screen (optional), hide the cursor, clear."""
        parts = []
        if self.use_alt_screen:
            parts.append(_ENTER_ALT_SCREEN)
        parts.append(_HIDE_CURSOR)
        parts.append(_CLEAR_SCREEN)
        self._stream.write("".join(parts))
        self._stream.flush()
        self._started = True

    def stop(self) -> None:
        """Restore the cursor and leave the alternate screen."""
        parts = [RESET, _SHOW_CURSOR]
        if self.use_alt_screen:
            parts.append(_EXIT_ALT_SCREEN)
        self._stream.write("".join(parts))
        self._stream.flush()
        self._started = False

    def __enter__(self) -> TerminalRenderer:
        self.start()
        return self

    def __exit__(self, *exc: object) -> None:
        self.stop()

    def force_redraw(self) -> None:
        """Invalidate the front buffer so the next present rewrites everything."""
        self._front = Surface(self.width, self.height)

    def present(self, surface: Surface) -> str:
        """Diff ``surface`` against the last frame, write the delta, return it.

        The returned string is exactly what was written, which makes the diff
        assertable in tests.
        """
        if surface.width != self.width or surface.height != self.height:
            raise ValueError("presented surface must match renderer dimensions")

        out: list[str] = []
        pen_fg: Color | None = None
        pen_bg: Color | None = None
        cursor: tuple[int, int] | None = None

        for y in range(self.height):
            for x in range(self.width):
                new = surface.get(x, y)
                if new == self._front.get(x, y):
                    continue
                if cursor != (x, y):
                    out.append(_move_to(x, y))
                # Re-emit color only when it differs from the current pen.
                if new.fg != pen_fg or new.bg != pen_bg:
                    out.append(RESET)
                    if new.fg is not None:
                        out.append(new.fg.fg_sequence())
                    if new.bg is not None:
                        out.append(new.bg.bg_sequence())
                    pen_fg, pen_bg = new.fg, new.bg
                out.append(new.char)
                cursor = (x + 1, y)

        if out:
            out.append(RESET)
        rendered = "".join(out)
        self._stream.write(rendered)
        self._stream.flush()
        surface.copy_into(self._front)
        return rendered

    def blank_surface(self) -> Surface:
        """Return a fresh empty surface matching the renderer's dimensions."""
        return Surface(self.width, self.height)

    def _front_cell(self, x: int, y: int) -> Cell:  # pragma: no cover - introspection
        """Expose the current front-buffer cell (testing/debugging aid)."""
        return self._front.get(x, y)


__all__ = ["TerminalRenderer"]
