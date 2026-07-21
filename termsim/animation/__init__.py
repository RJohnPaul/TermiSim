"""Animation subsystem (Layer 3).

Tween, timeline, and easing animation driven by the fixed-timestep clock. Builds
on ``termsim.math`` interpolation; spring-based motion is available directly from
``termsim.math`` (:class:`~termsim.math.Spring`).

    tweener = Tweener()
    tweener.to(lambda v: setattr(obj, "x", v), 0.0, 100.0, 1.0, ease_out_bounce)
    tweener.update(dt)
"""

from __future__ import annotations

from .easing import (
    EASINGS,
    Easing,
    ease_in_back,
    ease_in_bounce,
    ease_in_cubic,
    ease_in_elastic,
    ease_in_expo,
    ease_in_out_back,
    ease_in_out_bounce,
    ease_in_out_cubic,
    ease_in_out_elastic,
    ease_in_out_quad,
    ease_in_out_sine,
    ease_in_quad,
    ease_in_sine,
    ease_out_back,
    ease_out_bounce,
    ease_out_cubic,
    ease_out_elastic,
    ease_out_expo,
    ease_out_quad,
    ease_out_sine,
    linear,
)
from .tween import Timeline, Tween, Tweener

__all__ = [
    "EASINGS",
    "Easing",
    "Timeline",
    "Tween",
    "Tweener",
    "ease_in_back",
    "ease_in_bounce",
    "ease_in_cubic",
    "ease_in_elastic",
    "ease_in_expo",
    "ease_in_out_back",
    "ease_in_out_bounce",
    "ease_in_out_cubic",
    "ease_in_out_elastic",
    "ease_in_out_quad",
    "ease_in_out_sine",
    "ease_in_quad",
    "ease_in_sine",
    "ease_out_back",
    "ease_out_bounce",
    "ease_out_cubic",
    "ease_out_elastic",
    "ease_out_expo",
    "ease_out_quad",
    "ease_out_sine",
    "linear",
]
