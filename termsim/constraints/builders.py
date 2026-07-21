"""Composite constraint builders.

Convenience factories that assemble the joint primitives into the structures the
spec calls for — ropes, chains, bridges, and pendulums — and spawn the entities
into a world. Each returns the created body entities so callers can attach
sprites, colliders, or further joints.
"""

from __future__ import annotations

from termsim.ecs import Entity, World
from termsim.math import Transform, Vector2
from termsim.physics import RigidBody

from .joint import DistanceJoint, PinJoint


def make_pendulum(
    world: World,
    anchor: Vector2,
    bob: Vector2,
    *,
    mass: float = 1.0,
) -> Entity:
    """Spawn a bob pinned to ``anchor`` so it swings at a fixed radius."""
    entity = world.spawn(
        Transform(position=bob.copy()),
        RigidBody.dynamic(mass=mass),
    )
    world.spawn(PinJoint(entity, anchor.copy(), anchor.distance_to(bob)))
    return entity


def make_rope(
    world: World,
    start: Vector2,
    end: Vector2,
    segments: int,
    *,
    mass: float = 0.5,
    stiffness: float = 1.0,
) -> list[Entity]:
    """Spawn a chain of ``segments`` links; the first node is pinned at ``start``.

    Returns the node entities in order from ``start`` to ``end``.
    """
    if segments < 1:
        raise ValueError("a rope needs at least one segment")
    nodes: list[Entity] = []
    for i in range(segments + 1):
        position = start.lerp(end, i / segments)
        nodes.append(
            world.spawn(
                Transform(position=position),
                RigidBody.dynamic(mass=mass),
            )
        )
    world.spawn(PinJoint(nodes[0], start.copy(), 0.0))
    segment_length = start.distance_to(end) / segments
    for i in range(segments):
        world.spawn(DistanceJoint(nodes[i], nodes[i + 1], segment_length, stiffness))
    return nodes


def make_bridge(
    world: World,
    left: Vector2,
    right: Vector2,
    planks: int,
    *,
    mass: float = 1.0,
    stiffness: float = 1.0,
) -> list[Entity]:
    """Spawn a plank bridge pinned at both ends (a rope fixed at start and end)."""
    nodes = make_rope(world, left, right, planks, mass=mass, stiffness=stiffness)
    world.spawn(PinJoint(nodes[-1], right.copy(), 0.0))
    return nodes


__all__ = ["make_bridge", "make_pendulum", "make_rope"]
