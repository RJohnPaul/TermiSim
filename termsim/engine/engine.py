"""The engine orchestrator (Layer 4).

The one place allowed to wire subsystems into a running loop. ``Engine`` owns a
:class:`World`, a fixed-timestep :class:`FixedTimestepLoop`, a :class:`Camera`,
a drawing :class:`Canvas`, and (optionally) a :class:`TerminalRenderer`. It is
not a god object — it only sequences time, simulation, and presentation; all
behavior still lives in systems you add to ``engine.world``.

Headless use (tests, benchmarks, CI) needs no terminal: call :meth:`step` and
:meth:`render_frame` directly, or :meth:`run_headless`.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from typing import TextIO

from termsim.camera import Camera
from termsim.ecs import World
from termsim.renderer import (
    Backend,
    Canvas,
    Surface,
    TerminalRenderer,
    detect_backend,
)
from termsim.time import DEFAULT_DT, Clock, FixedTimestepLoop, RealClock

from .render import render_world


class Engine:
    """Sequences time, simulation, and rendering for a world."""

    __slots__ = (
        "_renderer",
        "camera",
        "canvas",
        "clock",
        "cols",
        "loop",
        "rows",
        "world",
    )

    def __init__(
        self,
        cols: int,
        rows: int,
        *,
        backend: Backend | None = None,
        world: World | None = None,
        dt: float = DEFAULT_DT,
        clock: Clock | None = None,
        stream: TextIO | None = None,
        use_alt_screen: bool = True,
    ) -> None:
        self.cols = cols
        self.rows = rows
        self.world = world if world is not None else World()
        chosen_backend = backend if backend is not None else detect_backend()
        self.canvas = Canvas(cols, rows, chosen_backend)
        self.camera = Camera(self.canvas.pixel_width, self.canvas.pixel_height)
        self.loop = FixedTimestepLoop(dt=dt)
        self.clock = clock if clock is not None else RealClock()
        self._renderer: TerminalRenderer | None = (
            TerminalRenderer(cols, rows, stream, use_alt_screen=use_alt_screen)
            if stream is not None
            else None
        )

    def add_system(self, system: object, *, name: str | None = None) -> None:
        """Register a system on the world's scheduler (convenience passthrough)."""
        self.world.systems.add(system, name=name)  # type: ignore[arg-type]

    def step(self, dt: float) -> None:
        """Advance one fixed simulation step (world + camera)."""
        self.world.step(dt)
        self.camera.update(dt)

    def render_frame(
        self, on_draw: Callable[[Engine], None] | None = None
    ) -> Surface:
        """Draw the world to the canvas, compose, and present if attached.

        ``on_draw`` (if given) runs *after* the world's visuals are drawn but
        *before* the canvas is composed and presented, so custom drawing —
        particles, fluids, overlays — is layered into the same frame.
        """
        render_world(self.world, self.camera, self.canvas)
        if on_draw is not None:
            on_draw(self)
        surface = self.canvas.compose()
        if self._renderer is not None:
            self._renderer.present(surface)
        return surface

    def run_headless(self, steps: int, dt: float | None = None) -> None:
        """Advance ``steps`` fixed steps with no rendering (tests/benchmarks)."""
        step_dt = self.loop.dt if dt is None else dt
        for _ in range(steps):
            self.step(step_dt)

    def run(
        self,
        *,
        duration: float | None = None,
        target_fps: int = 60,
        on_frame: Callable[[Engine], None] | None = None,
    ) -> None:
        """Run a real-time loop: fixed-step simulate, render, and pace to FPS.

        Stops after ``duration`` seconds (or runs until ``KeyboardInterrupt``).
        """
        frame_budget = 1.0 / target_fps
        if self._renderer is not None:
            self._renderer.start()
        try:
            start = self.clock.now()
            last = start
            while True:
                now = self.clock.now()
                self.loop.advance(now - last, self.step)
                last = now
                self.render_frame(on_frame)
                if duration is not None and now - start >= duration:
                    break
                spare = frame_budget - (self.clock.now() - now)
                if spare > 0.0:
                    time.sleep(spare)
        except KeyboardInterrupt:
            pass
        finally:
            if self._renderer is not None:
                self._renderer.stop()


__all__ = ["Engine"]
