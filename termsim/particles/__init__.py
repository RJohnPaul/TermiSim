"""Particle subsystem (Layer 3).

Pooled, data-oriented particle simulation. A :class:`ParticleEmitter` component
holds emission parameters and live particles; :class:`ParticleSystem` spawns,
integrates, and recycles them deterministically from the world RNG. Presets cover
fire, smoke, rain, snow, explosion, spark, and fountain effects.
"""

from __future__ import annotations

from .emitter import ParticleEmitter
from .particle import Particle
from .presets import explosion, fire, fountain, rain, smoke, snow, spark
from .render import render_particles
from .system import ParticleSystem

__all__ = [
    "Particle",
    "ParticleEmitter",
    "ParticleSystem",
    "explosion",
    "fire",
    "fountain",
    "rain",
    "render_particles",
    "smoke",
    "snow",
    "spark",
]
