"""Impulse-based contact resolution.

Two passes per contact:

* :func:`resolve_velocity` — applies a normal impulse (with restitution) so the
  bodies stop approaching, then a friction impulse clamped by the Coulomb model.
* :func:`correct_position` — nudges the bodies apart (Baumgarte positional
  correction with a slop tolerance) so they do not slowly sink into each other.

A missing :class:`RigidBody` is treated as an immovable, perfectly elastic,
frictionless anchor, so static scenery without a body still blocks motion.
"""

from __future__ import annotations

import math

from termsim.collisions import Contact
from termsim.ecs import World
from termsim.math import EPSILON, Transform, Vector2

from .body import RigidBody
from .config import PhysicsConfig


def resolve_velocity(world: World, contact: Contact) -> None:
    """Apply normal + friction impulses to separate the contacting bodies."""
    body_a = world.try_get(contact.a, RigidBody)
    body_b = world.try_get(contact.b, RigidBody)
    inv_a = body_a.inverse_mass if body_a else 0.0
    inv_b = body_b.inverse_mass if body_b else 0.0
    inv_sum = inv_a + inv_b
    if inv_sum == 0.0:
        return

    normal = contact.normal
    vel_a = body_a.velocity if body_a else Vector2.zero()
    vel_b = body_b.velocity if body_b else Vector2.zero()
    relative_normal = (vel_b - vel_a).dot(normal)
    if relative_normal >= 0.0:
        return  # already separating

    restitution = min(
        body_a.restitution if body_a else 1.0,
        body_b.restitution if body_b else 1.0,
    )
    normal_impulse = -(1.0 + restitution) * relative_normal / inv_sum
    impulse = normal * normal_impulse
    if body_a:
        body_a.velocity.add_scaled_(impulse, -inv_a)
    if body_b:
        body_b.velocity.add_scaled_(impulse, inv_b)

    # Friction (Coulomb), computed against the post-normal-impulse velocities.
    vel_a = body_a.velocity if body_a else Vector2.zero()
    vel_b = body_b.velocity if body_b else Vector2.zero()
    relative = vel_b - vel_a
    tangent = relative - normal * relative.dot(normal)
    tangent_len = tangent.length()
    if tangent_len <= EPSILON:
        return
    tangent = tangent * (1.0 / tangent_len)
    tangent_impulse = -relative.dot(tangent) / inv_sum
    friction = math.sqrt(
        (body_a.friction if body_a else 0.0) * (body_b.friction if body_b else 0.0)
    )
    limit = normal_impulse * friction
    if abs(tangent_impulse) > limit:
        tangent_impulse = math.copysign(limit, tangent_impulse)
    friction_vec = tangent * tangent_impulse
    if body_a:
        body_a.velocity.add_scaled_(friction_vec, -inv_a)
    if body_b:
        body_b.velocity.add_scaled_(friction_vec, inv_b)


def correct_position(world: World, contact: Contact, config: PhysicsConfig) -> None:
    """Push penetrating bodies apart proportionally to their inverse masses."""
    body_a = world.try_get(contact.a, RigidBody)
    body_b = world.try_get(contact.b, RigidBody)
    inv_a = body_a.inverse_mass if body_a else 0.0
    inv_b = body_b.inverse_mass if body_b else 0.0
    inv_sum = inv_a + inv_b
    if inv_sum == 0.0:
        return
    depth = contact.penetration - config.penetration_slop
    if depth <= 0.0:
        return
    correction = contact.normal * (depth / inv_sum * config.position_correction)
    world.get(contact.a, Transform).position.add_scaled_(correction, -inv_a)
    world.get(contact.b, Transform).position.add_scaled_(correction, inv_b)


__all__ = ["correct_position", "resolve_velocity"]
