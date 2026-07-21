"""A single particle.

Particles are pooled and mutated in place (never reallocated mid-flight), so the
fields are plain and the type is slotted. ``life`` counts down from ``max_life``
to zero; :attr:`age_fraction` (0 at birth, 1 at death) drives color/size fades.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from termsim.math import Vector2, clamp01


@dataclass(slots=True)
class Particle:
    """Pooled particle state."""

    position: Vector2 = field(default_factory=Vector2.zero)
    velocity: Vector2 = field(default_factory=Vector2.zero)
    life: float = 0.0
    max_life: float = 1.0
    size: float = 1.0
    alive: bool = False

    @property
    def age_fraction(self) -> float:
        """0 at birth, 1 at death (used to fade color and size)."""
        if self.max_life <= 0.0:
            return 1.0
        return clamp01(1.0 - self.life / self.max_life)


def reset_particle(particle: Particle) -> None:
    """Pool reset hook: mark a particle free and zero its motion."""
    particle.alive = False
    particle.velocity.set(0.0, 0.0)


__all__ = ["Particle", "reset_particle"]
