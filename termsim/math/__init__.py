"""TermSim math foundation (Layer 1).

The zero-dependency numeric core every other package builds on: vectors, the 2D
affine matrix and transform, bounding boxes, scalar interpolation, Bezier and
spring curves, a deterministic RNG, and coherent noise.

Everything the engine needs from this layer is re-exported here, so callers can
write ``from termsim.math import Vector2, Rng, fbm``.
"""

from __future__ import annotations

from .aabb import AABB
from .bezier import CubicBezier, QuadraticBezier
from .constants import (
    DEG_TO_RAD,
    EPSILON,
    EPSILON_LOOSE,
    HALF_PI,
    PI,
    RAD_TO_DEG,
    TAU,
)
from .interpolation import (
    approx_eq,
    clamp,
    clamp01,
    inverse_lerp,
    lerp,
    lerp_angle,
    lerp_clamped,
    move_toward,
    ping_pong,
    remap,
    sign,
    smootherstep,
    smoothstep,
    wrap,
    wrap_angle,
)
from .matrix import Matrix3
from .noise import PerlinNoise, fbm, perlin
from .rng import Rng
from .spring import Spring, Vector2Spring, critical_damping
from .transform import Transform
from .vector2 import Vector2
from .vector3 import Vector3

__all__ = [
    "AABB",
    "DEG_TO_RAD",
    "EPSILON",
    "EPSILON_LOOSE",
    "HALF_PI",
    "PI",
    "RAD_TO_DEG",
    "TAU",
    "CubicBezier",
    "Matrix3",
    "PerlinNoise",
    "QuadraticBezier",
    "Rng",
    "Spring",
    "Transform",
    "Vector2",
    "Vector2Spring",
    "Vector3",
    "approx_eq",
    "clamp",
    "clamp01",
    "critical_damping",
    "fbm",
    "inverse_lerp",
    "lerp",
    "lerp_angle",
    "lerp_clamped",
    "move_toward",
    "perlin",
    "ping_pong",
    "remap",
    "sign",
    "smootherstep",
    "smoothstep",
    "wrap",
    "wrap_angle",
]
