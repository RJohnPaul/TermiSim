"""Tests for the physics and constraints subsystems."""

from __future__ import annotations

import pytest

from termsim.collisions import BoxCollider, CircleCollider, Contact
from termsim.constraints import (
    ConstraintSystem,
    DistanceJoint,
    SpringJoint,
    make_pendulum,
)
from termsim.ecs import World
from termsim.events import CollisionEvent, TriggerEvent
from termsim.math import Transform, Vector2
from termsim.physics import PhysicsConfig, PhysicsSystem, RigidBody
from termsim.physics.solver import resolve_velocity


def _gravity_world(gravity: Vector2) -> tuple[World, PhysicsSystem]:
    world = World()
    system = PhysicsSystem(PhysicsConfig(gravity=gravity, allow_sleeping=False))
    world.systems.add(system)
    return world, system


def test_gravity_integration_matches_semi_implicit_euler() -> None:
    world, _ = _gravity_world(Vector2(0.0, 10.0))
    body = world.spawn(Transform(), RigidBody.dynamic())
    dt = 1.0 / 120.0
    steps = 120
    for _ in range(steps):
        world.step(dt)
    # Semi-implicit Euler: y = g*dt^2 * n(n+1)/2.
    expected = 10.0 * dt * dt * steps * (steps + 1) / 2.0
    assert world.get(body, Transform).position.y == pytest.approx(expected, rel=1e-9)


def test_static_body_never_moves() -> None:
    world, _ = _gravity_world(Vector2(0.0, 50.0))
    floor = world.spawn(Transform(position=Vector2(0.0, 10.0)), RigidBody.static())
    for _ in range(60):
        world.step(1.0 / 60.0)
    assert world.get(floor, Transform).position.y == 10.0


def test_elastic_head_on_swaps_velocities() -> None:
    world = World()
    a = world.spawn(Transform(), RigidBody(velocity=Vector2(1.0, 0.0), restitution=1.0))
    b = world.spawn(
        Transform(position=Vector2(0.9, 0.0)),
        RigidBody(velocity=Vector2(-1.0, 0.0), restitution=1.0),
    )
    contact = Contact(a, b, Vector2(1.0, 0.0), 0.1)
    resolve_velocity(world, contact)
    assert world.get(a, RigidBody).velocity.x == pytest.approx(-1.0)
    assert world.get(b, RigidBody).velocity.x == pytest.approx(1.0)


def test_ball_bounces_off_floor_without_tunneling() -> None:
    world, _ = _gravity_world(Vector2(0.0, 20.0))
    ball = world.spawn(
        Transform(position=Vector2(0.0, 0.0)),
        RigidBody.dynamic(restitution=0.8),
        CircleCollider(radius=0.5),
    )
    world.spawn(
        Transform(position=Vector2(0.0, 10.0)),
        RigidBody.static(restitution=0.8),
        BoxCollider(half_extents=Vector2(5.0, 1.0)),
    )
    bounced_up = False
    for _ in range(600):
        world.step(1.0 / 120.0)
        if world.get(ball, RigidBody).velocity.y < -0.5:
            bounced_up = True
    # Ball stayed above the floor surface (top at y=9), never tunneled through.
    assert world.get(ball, Transform).position.y < 9.6
    assert bounced_up


def test_collision_layers_filter_pairs() -> None:
    world, _ = _gravity_world(Vector2(0.0, 0.0))
    events: list[CollisionEvent] = []
    world.events.subscribe(CollisionEvent, events.append)
    world.spawn(
        Transform(position=Vector2(0.0, 0.0)),
        RigidBody.dynamic(),
        CircleCollider(radius=1.0, layer=0x1, mask=0x1),
    )
    world.spawn(
        Transform(position=Vector2(0.5, 0.0)),
        RigidBody.dynamic(),
        CircleCollider(radius=1.0, layer=0x2, mask=0x2),
    )
    world.step(1.0 / 120.0)
    assert events == []


def test_sensor_emits_trigger_without_response() -> None:
    world, _ = _gravity_world(Vector2(0.0, 0.0))
    triggers: list[TriggerEvent] = []
    world.events.subscribe(TriggerEvent, triggers.append)
    sensor = world.spawn(
        Transform(position=Vector2(0.0, 0.0)),
        CircleCollider(radius=1.0, is_sensor=True),
    )
    mover = world.spawn(
        Transform(position=Vector2(0.5, 0.0)),
        RigidBody.dynamic(),
        CircleCollider(radius=1.0),
    )
    world.step(1.0 / 120.0)
    assert len(triggers) == 1
    assert triggers[0].trigger == sensor
    assert triggers[0].other == mover
    # No physical separation applied to the mover.
    assert world.get(mover, Transform).position.x == pytest.approx(0.5)


def test_body_sleeps_when_idle() -> None:
    world = World()
    world.systems.add(
        PhysicsSystem(PhysicsConfig(gravity=Vector2(0.0, 0.0), sleep_time=0.1))
    )
    body = world.spawn(Transform(), RigidBody.dynamic())
    for _ in range(60):
        world.step(1.0 / 120.0)
    assert world.get(body, RigidBody).sleeping


def test_simulation_is_deterministic() -> None:
    def run() -> list[float]:
        world, _ = _gravity_world(Vector2(0.0, 9.8))
        for i in range(5):
            world.spawn(
                Transform(position=Vector2(float(i), 0.0)),
                RigidBody.dynamic(restitution=0.5),
                CircleCollider(radius=0.5),
            )
        for _ in range(200):
            world.step(1.0 / 120.0)
        return [
            transform.position.y
            for _e, (transform, _b) in world.query(Transform, RigidBody)
        ]

    assert run() == run()


def test_distance_joint_holds_length() -> None:
    world = World()
    world.systems.add(PhysicsSystem(PhysicsConfig(gravity=Vector2(0.0, 0.0))))
    world.systems.add(ConstraintSystem(iterations=10))
    a = world.spawn(Transform(position=Vector2(0.0, 0.0)), RigidBody.dynamic())
    b = world.spawn(Transform(position=Vector2(4.0, 0.0)), RigidBody.dynamic())
    world.spawn(DistanceJoint(a, b, length=2.0))
    for _ in range(120):
        world.step(1.0 / 120.0)
    pa = world.get(a, Transform).position
    pb = world.get(b, Transform).position
    assert pa.distance_to(pb) == pytest.approx(2.0, abs=1e-2)


def test_spring_joint_pulls_together() -> None:
    world = World()
    world.systems.add(PhysicsSystem(PhysicsConfig(gravity=Vector2(0.0, 0.0))))
    world.systems.add(ConstraintSystem())
    a = world.spawn(Transform(position=Vector2(0.0, 0.0)), RigidBody.dynamic())
    b = world.spawn(Transform(position=Vector2(6.0, 0.0)), RigidBody.dynamic())
    world.spawn(SpringJoint(a, b, rest_length=2.0, stiffness=40.0, damping=6.0))
    start = world.get(a, Transform).position.distance_to(
        world.get(b, Transform).position
    )
    for _ in range(240):
        world.step(1.0 / 120.0)
    end = world.get(a, Transform).position.distance_to(world.get(b, Transform).position)
    assert end < start
    assert end == pytest.approx(2.0, abs=0.5)


def test_pendulum_stays_on_its_arc() -> None:
    world = World()
    world.systems.add(PhysicsSystem(PhysicsConfig(gravity=Vector2(0.0, 20.0))))
    world.systems.add(ConstraintSystem(iterations=8))
    anchor = Vector2(0.0, 0.0)
    bob_start = Vector2(5.0, 0.0)
    bob = make_pendulum(world, anchor, bob_start)
    radius = anchor.distance_to(bob_start)
    for _ in range(240):
        world.step(1.0 / 120.0)
    assert anchor.distance_to(world.get(bob, Transform).position) == pytest.approx(
        radius, abs=1e-1
    )
    # It should have actually swung (moved off its start).
    assert world.get(bob, Transform).position.y > 0.5
