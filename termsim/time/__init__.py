"""Deterministic clock and fixed-timestep loop (Layer 2, core).

Determinism lives here: the simulation advances in fixed ``dt`` steps via an
accumulator, while rendering interpolates between states using
:attr:`FixedTimestepLoop.alpha`. The clock is injectable so tests can drive time
without touching the wall clock.
"""

from __future__ import annotations

from .clock import Clock, ManualClock, RealClock
from .loop import DEFAULT_DT, DEFAULT_MAX_FRAME_TIME, FixedTimestepLoop

__all__ = [
    "DEFAULT_DT",
    "DEFAULT_MAX_FRAME_TIME",
    "Clock",
    "FixedTimestepLoop",
    "ManualClock",
    "RealClock",
]
