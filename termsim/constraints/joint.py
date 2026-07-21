"""Joint components.

Joints are ordinary ECS components referencing the entities they constrain (by
id). They are solved by :class:`~termsim.constraints.system.ConstraintSystem`,
which runs after physics integration. Three primitives compose into the richer
structures (ropes, chains, bridges, pendulums):

* :class:`DistanceJoint` — keeps two bodies a fixed distance apart (rigid).
* :class:`SpringJoint` — a damped spring between two bodies (soft).
* :class:`PinJoint` — anchors one body to a fixed world point at a fixed radius.
"""

from __future__ import annotations

from dataclasses import dataclass

from termsim.ecs import Entity
from termsim.math import Vector2


@dataclass(slots=True)
class DistanceJoint:
    """A rigid distance constraint between two entities.

    ``stiffness`` in ``(0, 1]`` is the fraction of the positional error corrected
    per solver iteration — lower values yield a softer, rope-like joint.
    """

    a: Entity
    b: Entity
    length: float
    stiffness: float = 1.0


@dataclass(slots=True)
class SpringJoint:
    """A damped spring pulling two entities toward ``rest_length`` apart."""

    a: Entity
    b: Entity
    rest_length: float
    stiffness: float = 80.0
    damping: float = 4.0


@dataclass(slots=True)
class PinJoint:
    """Pins an entity to a fixed world ``anchor`` at distance ``length``."""

    entity: Entity
    anchor: Vector2
    length: float = 0.0


__all__ = ["DistanceJoint", "PinJoint", "SpringJoint"]
