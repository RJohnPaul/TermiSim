"""Numeric constants for the math foundation.

Centralizing these is the project's "no magic numbers" policy in practice: any
tolerance, angle, or limit used across the engine has a single named home here.
"""

from __future__ import annotations

import math

#: Smallest difference treated as "equal" for general float comparisons.
EPSILON: float = 1e-9

#: Looser tolerance for accumulated/iterative results (e.g. solver convergence).
EPSILON_LOOSE: float = 1e-6

#: ``math.pi``, re-exported so call sites can import everything from one place.
PI: float = math.pi

#: A full turn in radians (``2*pi``). Prefer this over ``2*math.pi``.
TAU: float = math.tau

#: Half a turn in radians.
HALF_PI: float = math.pi / 2.0

#: Multiply degrees by this to get radians.
DEG_TO_RAD: float = math.pi / 180.0

#: Multiply radians by this to get degrees.
RAD_TO_DEG: float = 180.0 / math.pi

__all__ = [
    "DEG_TO_RAD",
    "EPSILON",
    "EPSILON_LOOSE",
    "HALF_PI",
    "PI",
    "RAD_TO_DEG",
    "TAU",
]
