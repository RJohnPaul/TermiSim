"""The constraint solver system.

Runs *after* the physics system: springs inject impulses based on current
positions, then rigid distance and pin constraints are solved positionally over
a few iterations (a Gauss-Seidel / position-based-dynamics style sweep). More
iterations make ropes and chains stiffer at a linear cost.
"""

from __future__ import annotations

from termsim.ecs import World
from termsim.math import EPSILON, Transform, Vector2
from termsim.physics import RigidBody

from .joint import DistanceJoint, PinJoint, SpringJoint


class ConstraintSystem:
    """Solves spring, distance, and pin joints each step."""

    __slots__ = ("iterations",)

    def __init__(self, iterations: int = 6) -> None:
        if iterations < 1:
            raise ValueError("iterations must be >= 1")
        self.iterations = iterations

    def update(self, world: World, dt: float) -> None:
        """Apply spring impulses, then iterate the positional constraints."""
        for _eid, (spring,) in world.query(SpringJoint):
            self._solve_spring(world, spring, dt)
        for _ in range(self.iterations):
            for _eid, (joint,) in world.query(DistanceJoint):
                self._solve_distance(world, joint)
            for _eid, (pin,) in world.query(PinJoint):
                self._solve_pin(world, pin)

    def _solve_spring(self, world: World, spring: SpringJoint, dt: float) -> None:
        ta = world.try_get(spring.a, Transform)
        tb = world.try_get(spring.b, Transform)
        if ta is None or tb is None:
            return
        body_a = world.try_get(spring.a, RigidBody)
        body_b = world.try_get(spring.b, RigidBody)
        delta = tb.position - ta.position
        dist = delta.length()
        if dist < EPSILON:
            return
        normal = delta * (1.0 / dist)
        vel_a = body_a.velocity if body_a else Vector2.zero()
        vel_b = body_b.velocity if body_b else Vector2.zero()
        relative_normal = (vel_b - vel_a).dot(normal)
        force_mag = (
            -spring.stiffness * (dist - spring.rest_length)
            - spring.damping * relative_normal
        )
        impulse = normal * (force_mag * dt)
        if body_a:
            body_a.apply_impulse(-impulse)
        if body_b:
            body_b.apply_impulse(impulse)

    def _solve_distance(self, world: World, joint: DistanceJoint) -> None:
        ta = world.try_get(joint.a, Transform)
        tb = world.try_get(joint.b, Transform)
        if ta is None or tb is None:
            return
        body_a = world.try_get(joint.a, RigidBody)
        body_b = world.try_get(joint.b, RigidBody)
        inv_a = body_a.inverse_mass if body_a else 0.0
        inv_b = body_b.inverse_mass if body_b else 0.0
        inv_sum = inv_a + inv_b
        if inv_sum == 0.0:
            return
        delta = tb.position - ta.position
        dist = delta.length()
        if dist < EPSILON:
            return
        normal = delta * (1.0 / dist)
        error = (dist - joint.length) * joint.stiffness
        correction = normal * (error / inv_sum)
        ta.position.add_scaled_(correction, inv_a)
        tb.position.add_scaled_(correction, -inv_b)

    def _solve_pin(self, world: World, pin: PinJoint) -> None:
        transform = world.try_get(pin.entity, Transform)
        if transform is None:
            return
        delta = pin.anchor - transform.position
        dist = delta.length()
        if dist < EPSILON:
            return
        normal = delta * (1.0 / dist)  # from entity toward anchor
        error = dist - pin.length
        transform.position.add_scaled_(normal, error)
        body = world.try_get(pin.entity, RigidBody)
        if body is not None:
            # Remove the radial velocity component (inextensible string).
            radial = body.velocity.dot(normal)
            body.velocity.add_scaled_(normal, -radial)


__all__ = ["ConstraintSystem"]
