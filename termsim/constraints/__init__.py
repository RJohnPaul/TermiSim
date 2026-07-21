"""Constraints and joints (Layer 3).

A position-based constraint solver and the joints built on it. Joints are ECS
components; :class:`ConstraintSystem` solves them after physics integration.
Builders assemble the primitives into ropes, chains, bridges, and pendulums.
"""

from __future__ import annotations

from .builders import make_bridge, make_pendulum, make_rope
from .joint import DistanceJoint, PinJoint, SpringJoint
from .system import ConstraintSystem

__all__ = [
    "ConstraintSystem",
    "DistanceJoint",
    "PinJoint",
    "SpringJoint",
    "make_bridge",
    "make_pendulum",
    "make_rope",
]
