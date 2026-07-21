"""Tests for the particle subsystem."""

from __future__ import annotations

from termsim.ecs import World
from termsim.math import Rng, Transform, Vector2
from termsim.particles import (
    ParticleEmitter,
    ParticleSystem,
    explosion,
    fire,
)


def _world() -> tuple[World, ParticleSystem]:
    world = World(rng=Rng(123))
    system = ParticleSystem()
    world.systems.add(system)
    return world, system


def test_emitter_spawns_over_time() -> None:
    world, _ = _world()
    world.spawn(Transform(), ParticleEmitter(rate=60.0, lifetime=(10.0, 10.0)))
    for _ in range(10):
        world.step(1.0 / 60.0)
    _entity, (_t, emitter) = next(iter(world.query(Transform, ParticleEmitter)))
    # ~1 particle per step at 60/s with dt=1/60, none expired yet.
    assert emitter.live_count >= 8


def test_particles_expire() -> None:
    world, _ = _world()
    world.spawn(Transform(), ParticleEmitter(rate=30.0, lifetime=(0.1, 0.1)))
    for _ in range(60):
        world.step(1.0 / 60.0)
    _entity, (_t, emitter) = next(iter(world.query(Transform, ParticleEmitter)))
    # Short-lived particles reach a small steady state, not unbounded growth.
    assert emitter.live_count < 10


def test_max_particles_cap() -> None:
    world, _ = _world()
    world.spawn(
        Transform(),
        ParticleEmitter(rate=10000.0, lifetime=(100.0, 100.0), max_particles=50),
    )
    for _ in range(30):
        world.step(1.0 / 60.0)
    _entity, (_t, emitter) = next(iter(world.query(Transform, ParticleEmitter)))
    assert emitter.live_count <= 50


def test_burst() -> None:
    world, _ = _world()
    emitter = explosion()
    world.spawn(Transform(), emitter)
    emitter.emit_burst(40)
    world.step(1.0 / 60.0)
    assert emitter.live_count == 40


def test_pool_is_reused() -> None:
    world, _ = _world()
    emitter = ParticleEmitter(rate=30.0, lifetime=(0.1, 0.1))
    world.spawn(Transform(), emitter)
    for _ in range(120):
        world.step(1.0 / 60.0)
    # The pool should have recycled rather than allocated one object per spawn.
    assert emitter.pool.created < 40


def test_particle_motion_applies_velocity() -> None:
    world, _ = _world()
    emitter = ParticleEmitter(rate=0.0, lifetime=(5.0, 5.0), gravity=Vector2(0.0, 10.0))
    world.spawn(Transform(position=Vector2(0.0, 0.0)), emitter)
    emitter.emit_burst(1)
    world.step(1.0 / 60.0)
    particle = emitter.particles[0]
    # The particle moved from its spawn origin.
    assert particle.position != Vector2(0.0, 0.0)


def test_emission_is_deterministic() -> None:
    def run() -> list[tuple[float, float]]:
        world = World(rng=Rng(7))
        world.systems.add(ParticleSystem())
        emitter = fire()
        world.spawn(Transform(), emitter)
        for _ in range(30):
            world.step(1.0 / 60.0)
        return [(p.position.x, p.position.y) for p in emitter.particles]

    assert run() == run()
