"""Ready-made emitter presets.

Each returns a fresh :class:`ParticleEmitter` tuned for a common effect. They are
starting points — tweak the returned emitter's fields freely. Direction is in
radians with ``-y`` up (matching the engine's screen-down convention), so
"upward" effects use ``-TAU/4``.
"""

from __future__ import annotations

from termsim.math import TAU, Vector2
from termsim.renderer import Color

from .emitter import ParticleEmitter

_UP = -TAU / 4.0
_DOWN = TAU / 4.0


def fire() -> ParticleEmitter:
    """Rising flames: warm colors, slight upward buoyancy, short life."""
    return ParticleEmitter(
        rate=60.0,
        lifetime=(0.4, 0.9),
        speed=(8.0, 16.0),
        direction=_UP,
        spread=TAU / 10.0,
        gravity=Vector2(0.0, -6.0),
        start_color=Color(255, 220, 90),
        end_color=Color(200, 40, 0),
        size=1.0,
    )


def smoke() -> ParticleEmitter:
    """Slow grey smoke that rises and drags to a stop."""
    return ParticleEmitter(
        rate=24.0,
        lifetime=(1.5, 3.0),
        speed=(3.0, 7.0),
        direction=_UP,
        spread=TAU / 12.0,
        gravity=Vector2(0.0, -2.0),
        drag=0.6,
        start_color=Color(120, 120, 120),
        end_color=Color(30, 30, 30),
        size=2.0,
    )


def rain() -> ParticleEmitter:
    """Fast downward streaks; pair with a wide horizontal offset spawn."""
    return ParticleEmitter(
        rate=120.0,
        lifetime=(0.8, 1.2),
        speed=(40.0, 55.0),
        direction=_DOWN,
        spread=TAU / 64.0,
        gravity=Vector2(0.0, 20.0),
        start_color=Color(120, 170, 255),
        end_color=Color(70, 110, 200),
        size=1.0,
    )


def snow() -> ParticleEmitter:
    """Slow drifting snowflakes."""
    return ParticleEmitter(
        rate=40.0,
        lifetime=(3.0, 6.0),
        speed=(3.0, 6.0),
        direction=_DOWN,
        spread=TAU / 6.0,
        gravity=Vector2(0.0, 2.0),
        drag=0.3,
        start_color=Color(255, 255, 255),
        end_color=Color(200, 220, 255),
        size=1.0,
    )


def explosion() -> ParticleEmitter:
    """One-shot radial blast. Call ``emit_burst(n)`` then let it fade."""
    return ParticleEmitter(
        rate=0.0,
        lifetime=(0.5, 1.1),
        speed=(20.0, 45.0),
        direction=0.0,
        spread=TAU,
        gravity=Vector2(0.0, 18.0),
        drag=1.2,
        start_color=Color(255, 240, 180),
        end_color=Color(180, 30, 0),
        size=1.0,
    )


def spark() -> ParticleEmitter:
    """Short, fast radial sparks."""
    return ParticleEmitter(
        rate=0.0,
        lifetime=(0.2, 0.5),
        speed=(25.0, 60.0),
        direction=0.0,
        spread=TAU,
        gravity=Vector2(0.0, 30.0),
        start_color=Color(255, 255, 200),
        end_color=Color(255, 140, 0),
        size=1.0,
    )


def fountain() -> ParticleEmitter:
    """An upward jet of water that arcs back down under gravity."""
    return ParticleEmitter(
        rate=80.0,
        lifetime=(1.2, 2.0),
        speed=(28.0, 40.0),
        direction=_UP,
        spread=TAU / 16.0,
        gravity=Vector2(0.0, 40.0),
        start_color=Color(120, 200, 255),
        end_color=Color(60, 120, 220),
        size=1.0,
    )


__all__ = [
    "explosion",
    "fire",
    "fountain",
    "rain",
    "smoke",
    "snow",
    "spark",
]
