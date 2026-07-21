"""Entity-Component-System substrate (Layer 2, core).

The backbone of TermSim. Entities are ids, components are plain (usually slotted)
data, systems are logic over component queries. The :class:`World` owns storage,
:class:`Resources`, the event bus, the RNG, and a :class:`Scheduler`. No global
state — a ``World`` is an object you create and pass.

    world = World()
    ball = world.spawn(Position(0, 0), Velocity(1, 0))
    for entity, (pos, vel) in world.query(Position, Velocity):
        pos.x += vel.x
"""

from __future__ import annotations

from .entity import Entity
from .resources import Resources
from .system import Scheduler, System, SystemFn
from .world import World

__all__ = [
    "Entity",
    "Resources",
    "Scheduler",
    "System",
    "SystemFn",
    "World",
]
