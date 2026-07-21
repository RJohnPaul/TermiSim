"""Easing functions.

Each easing maps a normalized time ``t`` in ``[0, 1]`` to an eased progress
(also nominally in ``[0, 1]``, though ``back`` and ``elastic`` overshoot). These
are the curves the tween engine applies. Names follow the common Penner/`easings.net`
convention. A name-keyed :data:`EASINGS` registry is provided for data-driven use.
"""

from __future__ import annotations

import math
from collections.abc import Callable

Easing = Callable[[float], float]

_C1 = 1.70158
_C2 = _C1 * 1.525
_C3 = _C1 + 1.0
_C4 = (2.0 * math.pi) / 3.0
_C5 = (2.0 * math.pi) / 4.5


def linear(t: float) -> float:
    return t


def ease_in_quad(t: float) -> float:
    return t * t


def ease_out_quad(t: float) -> float:
    return 1.0 - (1.0 - t) * (1.0 - t)


def ease_in_out_quad(t: float) -> float:
    return 2.0 * t * t if t < 0.5 else 1.0 - (-2.0 * t + 2.0) ** 2 / 2.0


def ease_in_cubic(t: float) -> float:
    return t * t * t


def ease_out_cubic(t: float) -> float:
    return 1.0 - (1.0 - t) ** 3


def ease_in_out_cubic(t: float) -> float:
    return 4.0 * t * t * t if t < 0.5 else 1.0 - (-2.0 * t + 2.0) ** 3 / 2.0


def ease_in_sine(t: float) -> float:
    return 1.0 - math.cos((t * math.pi) / 2.0)


def ease_out_sine(t: float) -> float:
    return math.sin((t * math.pi) / 2.0)


def ease_in_out_sine(t: float) -> float:
    return -(math.cos(math.pi * t) - 1.0) / 2.0


def ease_in_expo(t: float) -> float:
    return 0.0 if t == 0.0 else math.pow(2.0, 10.0 * t - 10.0)


def ease_out_expo(t: float) -> float:
    return 1.0 if t == 1.0 else 1.0 - math.pow(2.0, -10.0 * t)


def ease_in_back(t: float) -> float:
    return _C3 * t * t * t - _C1 * t * t


def ease_out_back(t: float) -> float:
    return 1.0 + _C3 * (t - 1.0) ** 3 + _C1 * (t - 1.0) ** 2


def ease_in_out_back(t: float) -> float:
    if t < 0.5:
        return ((2.0 * t) ** 2 * ((_C2 + 1.0) * 2.0 * t - _C2)) / 2.0
    return ((2.0 * t - 2.0) ** 2 * ((_C2 + 1.0) * (t * 2.0 - 2.0) + _C2) + 2.0) / 2.0


def ease_out_elastic(t: float) -> float:
    if t == 0.0 or t == 1.0:
        return t
    return math.pow(2.0, -10.0 * t) * math.sin((t * 10.0 - 0.75) * _C4) + 1.0


def ease_in_elastic(t: float) -> float:
    if t == 0.0 or t == 1.0:
        return t
    return -math.pow(2.0, 10.0 * t - 10.0) * math.sin((t * 10.0 - 10.75) * _C4)


def ease_in_out_elastic(t: float) -> float:
    if t == 0.0 or t == 1.0:
        return t
    if t < 0.5:
        return (
            -(math.pow(2.0, 20.0 * t - 10.0) * math.sin((20.0 * t - 11.125) * _C5))
            / 2.0
        )
    return (
        math.pow(2.0, -20.0 * t + 10.0) * math.sin((20.0 * t - 11.125) * _C5)
    ) / 2.0 + 1.0


def ease_out_bounce(t: float) -> float:
    n1 = 7.5625
    d1 = 2.75
    if t < 1.0 / d1:
        return n1 * t * t
    if t < 2.0 / d1:
        t -= 1.5 / d1
        return n1 * t * t + 0.75
    if t < 2.5 / d1:
        t -= 2.25 / d1
        return n1 * t * t + 0.9375
    t -= 2.625 / d1
    return n1 * t * t + 0.984375


def ease_in_bounce(t: float) -> float:
    return 1.0 - ease_out_bounce(1.0 - t)


def ease_in_out_bounce(t: float) -> float:
    if t < 0.5:
        return (1.0 - ease_out_bounce(1.0 - 2.0 * t)) / 2.0
    return (1.0 + ease_out_bounce(2.0 * t - 1.0)) / 2.0


EASINGS: dict[str, Easing] = {
    "linear": linear,
    "in_quad": ease_in_quad,
    "out_quad": ease_out_quad,
    "in_out_quad": ease_in_out_quad,
    "in_cubic": ease_in_cubic,
    "out_cubic": ease_out_cubic,
    "in_out_cubic": ease_in_out_cubic,
    "in_sine": ease_in_sine,
    "out_sine": ease_out_sine,
    "in_out_sine": ease_in_out_sine,
    "in_expo": ease_in_expo,
    "out_expo": ease_out_expo,
    "in_back": ease_in_back,
    "out_back": ease_out_back,
    "in_out_back": ease_in_out_back,
    "in_elastic": ease_in_elastic,
    "out_elastic": ease_out_elastic,
    "in_out_elastic": ease_in_out_elastic,
    "in_bounce": ease_in_bounce,
    "out_bounce": ease_out_bounce,
    "in_out_bounce": ease_in_out_bounce,
}

__all__ = [
    "EASINGS",
    "Easing",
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
