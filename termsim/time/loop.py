"""Fixed-timestep loop with render interpolation.

The simulation must advance in fixed ``dt`` increments for determinism, while
rendering runs at whatever rate the terminal allows. This is the classic
accumulator pattern (Glenn Fiedler's "Fix Your Timestep"): each variable-length
frame is broken into zero or more fixed steps, and the leftover fraction
(:attr:`alpha`) lets the renderer interpolate between the two latest states.

``max_frame_time`` clamps the accumulator so a long pause (a debugger break, a GC
spike) cannot trigger a "spiral of death" where the loop tries to catch up
forever.
"""

from __future__ import annotations

from collections.abc import Callable

#: Default simulation rate: 120 fixed steps per second.
DEFAULT_DT = 1.0 / 120.0
#: Default ceiling on a single frame's simulated time (anti spiral-of-death).
DEFAULT_MAX_FRAME_TIME = 0.25


class FixedTimestepLoop:
    """Accumulates real time and emits fixed-size simulation steps."""

    __slots__ = ("_accumulator", "dt", "max_frame_time", "steps_taken")

    def __init__(
        self,
        dt: float = DEFAULT_DT,
        max_frame_time: float = DEFAULT_MAX_FRAME_TIME,
    ) -> None:
        if dt <= 0.0:
            raise ValueError("dt must be positive")
        self.dt = dt
        self.max_frame_time = max_frame_time
        self._accumulator = 0.0
        self.steps_taken = 0

    @property
    def alpha(self) -> float:
        """Fraction into the next step, in ``[0, 1)`` — the interpolation factor."""
        return self._accumulator / self.dt

    def advance(self, frame_time: float, step: Callable[[float], None]) -> int:
        """Run ``step(dt)`` as many whole steps as ``frame_time`` allows.

        Args:
            frame_time: Real seconds elapsed since the previous call.
            step: The fixed-step callback, invoked with the constant ``dt``.

        Returns:
            The number of steps executed this call.
        """
        self._accumulator += min(frame_time, self.max_frame_time)
        count = 0
        while self._accumulator >= self.dt:
            step(self.dt)
            self._accumulator -= self.dt
            count += 1
        self.steps_taken += count
        return count

    def reset(self) -> None:
        """Clear the accumulator and step counter."""
        self._accumulator = 0.0
        self.steps_taken = 0


__all__ = ["DEFAULT_DT", "DEFAULT_MAX_FRAME_TIME", "FixedTimestepLoop"]
