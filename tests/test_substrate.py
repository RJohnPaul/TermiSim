"""Tests for the core substrate: time, events, and the ECS world."""

from __future__ import annotations

from dataclasses import dataclass

import pytest

from termsim.ecs import Resources, Scheduler, World
from termsim.events import EventBus, KeyEvent, TickEvent
from termsim.time import FixedTimestepLoop, ManualClock


# -- test components --------------------------------------------------------
@dataclass(slots=True)
class Position:
    x: float = 0.0
    y: float = 0.0


@dataclass(slots=True)
class Velocity:
    dx: float = 0.0
    dy: float = 0.0


@dataclass(slots=True)
class Tag:
    name: str = ""


# -- time -------------------------------------------------------------------
def test_manual_clock() -> None:
    clock = ManualClock(start=1.0)
    assert clock.now() == 1.0
    assert clock.advance(0.5) == 1.5
    with pytest.raises(ValueError):
        clock.advance(-1.0)


def test_fixed_timestep_steps_and_alpha() -> None:
    loop = FixedTimestepLoop(dt=0.1)
    calls: list[float] = []
    steps = loop.advance(0.25, calls.append)
    assert steps == 2
    assert calls == [0.1, 0.1]
    assert loop.alpha == pytest.approx(0.5)


def test_fixed_timestep_clamps_spiral() -> None:
    loop = FixedTimestepLoop(dt=0.1, max_frame_time=0.2)
    steps = loop.advance(10.0, lambda _dt: None)
    assert steps == 2  # clamped to max_frame_time, not 100 steps


def test_fixed_timestep_invalid_dt() -> None:
    with pytest.raises(ValueError):
        FixedTimestepLoop(dt=0.0)


# -- events -----------------------------------------------------------------
def test_event_bus_publish_order() -> None:
    bus = EventBus()
    seen: list[str] = []
    bus.subscribe(KeyEvent, lambda e: seen.append(f"a:{e.key}"))
    bus.subscribe(KeyEvent, lambda e: seen.append(f"b:{e.key}"))
    bus.publish(KeyEvent("x"))
    assert seen == ["a:x", "b:x"]


def test_event_bus_unsubscribe() -> None:
    bus = EventBus()
    seen: list[str] = []
    handler = lambda e: seen.append(e.key)  # noqa: E731
    bus.subscribe(KeyEvent, handler)
    bus.unsubscribe(KeyEvent, handler)
    bus.publish(KeyEvent("x"))
    assert seen == []


def test_event_bus_emit_drain() -> None:
    bus = EventBus()
    seen: list[float] = []
    bus.subscribe(TickEvent, lambda e: seen.append(e.dt))
    bus.emit(TickEvent(0.1))
    bus.emit(TickEvent(0.2))
    assert seen == []  # not dispatched until drained
    assert bus.drain() == 2
    assert seen == [0.1, 0.2]


def test_event_bus_reentrant_emit() -> None:
    bus = EventBus()
    seen: list[str] = []

    def on_key(event: KeyEvent) -> None:
        seen.append(event.key)
        if event.key == "a":
            bus.emit(KeyEvent("b"))

    bus.subscribe(KeyEvent, on_key)
    bus.emit(KeyEvent("a"))
    bus.drain()
    assert seen == ["a", "b"]


# -- resources --------------------------------------------------------------
def test_resources() -> None:
    res = Resources()
    res.set(Tag("config"))
    assert res.has(Tag)
    assert res.get(Tag).name == "config"
    assert res.try_get(Position) is None
    res.remove(Tag)
    assert not res.has(Tag)
    with pytest.raises(KeyError):
        res.get(Tag)


# -- ecs world --------------------------------------------------------------
def test_spawn_and_lifecycle() -> None:
    world = World()
    a = world.spawn(Position(1, 2))
    b = world.spawn(Position(3, 4))
    assert a != b
    assert world.count() == 2
    assert world.is_alive(a)
    world.despawn(a)
    assert not world.is_alive(a)
    assert world.count() == 1
    world.despawn(a)  # idempotent


def test_component_access() -> None:
    world = World()
    e = world.spawn(Position(1, 2))
    assert world.get(e, Position).x == 1
    assert world.try_get(e, Velocity) is None
    world.add(e, Velocity(5, 0))
    assert world.has(e, Position, Velocity)
    world.remove(e, Velocity)
    assert not world.has(e, Velocity)


def test_add_to_dead_entity_raises() -> None:
    world = World()
    e = world.spawn()
    world.despawn(e)
    with pytest.raises(KeyError):
        world.add(e, Position())


def test_query_filters_and_order() -> None:
    world = World()
    e1 = world.spawn(Position(0, 0), Velocity(1, 1))
    world.spawn(Position(0, 0))  # no velocity -> excluded
    e3 = world.spawn(Position(0, 0), Velocity(2, 2))
    matched = [(eid, vel.dx) for eid, (_pos, vel) in world.query(Position, Velocity)]
    assert matched == [(e1, 1.0), (e3, 2.0)]


def test_view_single_component() -> None:
    world = World()
    world.spawn(Position(1, 1))
    world.spawn(Velocity(2, 2))
    positions = [pos.x for _eid, pos in world.view(Position)]
    assert positions == [1.0]


def test_world_step_runs_systems_in_order_and_drains() -> None:
    world = World()
    log: list[str] = []
    world.events.subscribe(TickEvent, lambda e: log.append("tick"))

    def move(w: World, dt: float) -> None:
        for _eid, (pos, vel) in w.query(Position, Velocity):
            pos.x += vel.dx * dt
        log.append("move")

    def announce(w: World, dt: float) -> None:
        log.append("announce")
        w.events.emit(TickEvent(dt))

    world.systems.add(move)
    world.systems.add(announce)
    e = world.spawn(Position(0, 0), Velocity(10, 0))

    world.step(1.0)
    assert world.get(e, Position).x == 10.0
    assert log == ["move", "announce", "tick"]


def test_scheduler_accepts_object_systems() -> None:
    class Counter:
        def __init__(self) -> None:
            self.count = 0

        def update(self, world: World, dt: float) -> None:
            self.count += 1

    scheduler = Scheduler()
    counter = Counter()
    scheduler.add(counter, name="counter")
    scheduler.add(lambda w, dt: None, name="noop")
    assert scheduler.names() == ["counter", "noop"]
    assert len(scheduler) == 2
    scheduler.update(World(), 0.016)
    assert counter.count == 1
