"""The rigid body component.

A ``RigidBody`` carries the dynamic state that the physics system integrates:
velocity, mass, material response (restitution, friction), and a per-step force
accumulator. Position lives separately in the entity's
:class:`~termsim.math.Transform`, keeping data composable.

Three body kinds follow the usual convention:

* ``STATIC`` — never moves; infinite mass (walls, ground).
* ``DYNAMIC`` — fully simulated (affected by forces and collisions).
* ``KINEMATIC`` — moves by its velocity but is immovable by collisions
  (scripted platforms).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum, auto

from termsim.math import Vector2


class BodyKind(Enum):
    """How a body participates in the simulation."""

    STATIC = auto()
    DYNAMIC = auto()
    KINEMATIC = auto()


@dataclass(slots=True)
class RigidBody:
    """Dynamic state for a physics entity (position is in its Transform)."""

    kind: BodyKind = BodyKind.DYNAMIC
    velocity: Vector2 = field(default_factory=Vector2.zero)
    angular_velocity: float = 0.0
    mass: float = 1.0
    restitution: float = 0.2
    friction: float = 0.3
    linear_damping: float = 0.0
    gravity_scale: float = 1.0
    sleeping: bool = False
    force: Vector2 = field(default_factory=Vector2.zero)
    sleep_timer: float = 0.0

    @property
    def inverse_mass(self) -> float:
        """``1/mass`` for dynamic bodies, ``0`` for static/kinematic (immovable)."""
        if self.kind is not BodyKind.DYNAMIC or self.mass <= 0.0:
            return 0.0
        return 1.0 / self.mass

    @property
    def is_movable(self) -> bool:
        """True if integration should move this body (dynamic or kinematic)."""
        return self.kind is not BodyKind.STATIC

    def apply_force(self, force: Vector2) -> None:
        """Accumulate a force to be applied on the next integration step."""
        self.force += force
        self.wake()

    def apply_impulse(self, impulse: Vector2) -> None:
        """Apply an instantaneous change in momentum (``dv = impulse / mass``)."""
        self.velocity.add_scaled_(impulse, self.inverse_mass)
        self.wake()

    def wake(self) -> None:
        """Mark the body active and reset its sleep timer."""
        self.sleeping = False
        self.sleep_timer = 0.0

    @classmethod
    def static(cls, *, restitution: float = 0.2, friction: float = 0.5) -> RigidBody:
        """Construct an immovable body (e.g. a wall or floor)."""
        return cls(kind=BodyKind.STATIC, restitution=restitution, friction=friction)

    @classmethod
    def dynamic(
        cls,
        *,
        mass: float = 1.0,
        restitution: float = 0.2,
        friction: float = 0.3,
        linear_damping: float = 0.0,
        gravity_scale: float = 1.0,
    ) -> RigidBody:
        """Construct a fully simulated body."""
        return cls(
            kind=BodyKind.DYNAMIC,
            mass=mass,
            restitution=restitution,
            friction=friction,
            linear_damping=linear_damping,
            gravity_scale=gravity_scale,
        )

    @classmethod
    def kinematic(cls) -> RigidBody:
        """Construct a velocity-driven, collision-immovable body."""
        return cls(kind=BodyKind.KINEMATIC)


__all__ = ["BodyKind", "RigidBody"]
