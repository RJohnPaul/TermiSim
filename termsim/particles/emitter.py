"""The particle emitter component.

A ``ParticleEmitter`` is attached to an entity (alongside a ``Transform``) and
holds both its emission parameters and its live particles. Continuous emission is
rate-based; one-shot effects use :meth:`emit_burst`. An :class:`ObjectPool`
recycles dead particles so steady-state emission allocates nothing.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from termsim.math import TAU, Vector2
from termsim.renderer import Color
from termsim.utils import ObjectPool

from .particle import Particle, reset_particle


def _make_pool() -> ObjectPool[Particle]:
    return ObjectPool(Particle, reset=reset_particle)


@dataclass(slots=True)
class ParticleEmitter:
    """Emission parameters plus the pool and list of live particles."""

    rate: float = 30.0
    lifetime: tuple[float, float] = (0.6, 1.2)
    speed: tuple[float, float] = (6.0, 14.0)
    direction: float = -TAU / 4.0  # default: emit "up" (-y)
    spread: float = TAU / 6.0
    gravity: Vector2 = field(default_factory=Vector2.zero)
    drag: float = 0.0
    start_color: Color = field(default_factory=lambda: Color(255, 255, 255))
    end_color: Color = field(default_factory=lambda: Color(255, 255, 255))
    size: float = 1.0
    max_particles: int = 256
    offset: Vector2 = field(default_factory=Vector2.zero)
    emitting: bool = True
    particles: list[Particle] = field(default_factory=list)
    pending_burst: int = 0
    accumulator: float = 0.0
    pool: ObjectPool[Particle] = field(default_factory=_make_pool)

    def emit_burst(self, count: int) -> None:
        """Queue ``count`` particles to spawn on the next system update."""
        self.pending_burst += count

    @property
    def live_count(self) -> int:
        """Number of currently alive particles."""
        return sum(1 for p in self.particles if p.alive)


__all__ = ["ParticleEmitter"]
