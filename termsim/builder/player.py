"""Playing back a builder project outside the editor.

:func:`play` follows the house convention of the examples: animate when the
output is a real terminal, otherwise print a single composed frame (so piping
an exported animation into a file still produces something meaningful). It is
what exported scripts and ``python -m termsim.builder --play`` call.
"""

from __future__ import annotations

import sys
import time as _time
from typing import TextIO

from termsim.renderer import BrailleBackend, Canvas, TerminalRenderer

from .model import Project
from .render import compose_frame


def play(
    project: Project,
    stream: TextIO | None = None,
    *,
    animate: bool | None = None,
    loops: int = 1,
) -> None:
    """Play ``project`` on ``stream`` (default stdout).

    ``animate=None`` animates exactly when the stream is a TTY. ``loops <= 0``
    repeats until interrupted; Ctrl-C always restores the terminal cleanly.
    The static fallback prints the frame at the animation's midpoint.
    """
    out: TextIO = sys.stdout if stream is None else stream
    if animate is None:
        isatty = getattr(out, "isatty", None)
        animate = bool(isatty()) if callable(isatty) else False

    canvas = Canvas(project.cols, project.rows, BrailleBackend())
    if not animate:
        out.write(compose_frame(project, project.duration / 2.0, canvas).to_text())
        out.write(
            f"\n{project.name}: frame at t={project.duration / 2.0:.2f}s"
            f" of {project.duration:.2f}s (run in a terminal to animate)\n"
        )
        return

    fps = max(1, project.fps)
    dt = 1.0 / fps
    frame_count = max(1, round(project.duration * fps))
    renderer = TerminalRenderer(project.cols, project.rows, out)
    played = 0
    try:
        with renderer:
            while loops <= 0 or played < loops:
                for index in range(frame_count):
                    start = _time.perf_counter()
                    renderer.present(compose_frame(project, index * dt, canvas))
                    spare = dt - (_time.perf_counter() - start)
                    if spare > 0.0:
                        _time.sleep(spare)
                played += 1
    except KeyboardInterrupt:
        pass


__all__ = ["play"]
