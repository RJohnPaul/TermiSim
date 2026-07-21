"""Tunable parameters for the physics step.

Passed to :class:`~termsim.physics.system.PhysicsSystem` at construction (explicit
dependency injection — no hidden globals). Defaults are tuned for the
cells-per-second scale typical of terminal scenes, where +y points downward.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from termsim.math import Vector2


def _default_gravity() -> Vector2:
    return Vector2(0.0, 30.0)


@dataclass(slots=True)
class PhysicsConfig:
    """Solver and integration tuning."""

    #: Constant acceleration applied to dynamic bodies (cells/s^2, +y is down).
    gravity: Vector2 = field(default_factory=_default_gravity)
    #: Velocity solver iterations per step (more = stiffer stacks, more cost).
    velocity_iterations: int = 8
    #: Fraction of penetration corrected positionally each step (Baumgarte).
    position_correction: float = 0.2
    #: Penetration tolerated without correction (prevents jitter).
    penetration_slop: float = 0.01
    #: Broad-phase grid cell size (world units).
    broadphase_cell_size: float = 8.0
    #: Speed below which a body is a candidate for sleeping.
    sleep_linear_threshold: float = 0.05
    #: Seconds a body must stay slow before it sleeps.
    sleep_time: float = 0.5
    #: Whether bodies may sleep at all.
    allow_sleeping: bool = True


__all__ = ["PhysicsConfig"]
