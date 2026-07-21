"""The ECS world: entity lifecycle, component storage, queries, and stepping.

The ``World`` is the one object you pass around. It owns:

* entity ids and their liveness (insertion-ordered for deterministic iteration),
* component storage as ``{component_type: {entity: component}}``,
* a :class:`~termsim.ecs.resources.Resources` bag of singletons,
* a per-world :class:`~termsim.events.bus.EventBus` and
  :class:`~termsim.math.rng.Rng` (no globals — determinism),
* a :class:`~termsim.ecs.system.Scheduler` driven by :meth:`step`.

Components are plain objects (typically slotted dataclasses); there is no base
class to inherit. Behavior is added by registering systems, not by subclassing.
"""

from __future__ import annotations

from collections.abc import Iterator
from typing import TypeVar, overload

from termsim.events import EventBus
from termsim.math import Rng

from .entity import Entity
from .resources import Resources
from .system import Scheduler

C = TypeVar("C")
C1 = TypeVar("C1")
C2 = TypeVar("C2")
C3 = TypeVar("C3")
C4 = TypeVar("C4")


class World:
    """A container of entities, components, systems, resources, and events."""

    __slots__ = (
        "_components",
        "_entities",
        "_next_id",
        "events",
        "resources",
        "rng",
        "systems",
    )

    def __init__(
        self,
        *,
        rng: Rng | None = None,
        events: EventBus | None = None,
    ) -> None:
        self._next_id = 1
        self._entities: dict[Entity, None] = {}
        self._components: dict[type, dict[Entity, object]] = {}
        self.resources = Resources()
        self.events = events if events is not None else EventBus()
        self.rng = rng if rng is not None else Rng()
        self.systems = Scheduler()

    # -- entity lifecycle ---------------------------------------------------

    def spawn(self, *components: object) -> Entity:
        """Create an entity with the given components; return its id."""
        entity = Entity(self._next_id)
        self._next_id += 1
        self._entities[entity] = None
        for component in components:
            self._components.setdefault(type(component), {})[entity] = component
        return entity

    def despawn(self, entity: Entity) -> None:
        """Destroy an entity and all its components (no error if already gone)."""
        if self._entities.pop(entity, "missing") != "missing":
            for store in self._components.values():
                store.pop(entity, None)

    def is_alive(self, entity: Entity) -> bool:
        """True if ``entity`` currently exists."""
        return entity in self._entities

    def count(self) -> int:
        """Number of live entities."""
        return len(self._entities)

    # -- component access ---------------------------------------------------

    def add(self, entity: Entity, component: object) -> None:
        """Attach (or replace) a component on a live entity."""
        if entity not in self._entities:
            raise KeyError(f"entity {entity} is not alive")
        self._components.setdefault(type(component), {})[entity] = component

    def remove(self, entity: Entity, component_type: type) -> None:
        """Detach a component type from an entity (no error if absent)."""
        store = self._components.get(component_type)
        if store is not None:
            store.pop(entity, None)

    def get(self, entity: Entity, component_type: type[C]) -> C:
        """Return a component, raising ``KeyError`` if the entity lacks it."""
        value = self._components[component_type][entity]
        assert isinstance(value, component_type)
        return value

    def try_get(self, entity: Entity, component_type: type[C]) -> C | None:
        """Return a component, or ``None`` if the entity lacks it."""
        value = self._components.get(component_type, {}).get(entity)
        if value is None:
            return None
        assert isinstance(value, component_type)
        return value

    def has(self, entity: Entity, *component_types: type) -> bool:
        """True if ``entity`` has every one of ``component_types``."""
        return all(entity in self._components.get(ct, {}) for ct in component_types)

    # -- queries ------------------------------------------------------------

    def view(self, component_type: type[C]) -> Iterator[tuple[Entity, C]]:
        """Iterate ``(entity, component)`` for a single component type."""
        store = self._components.get(component_type, {})
        for entity in self._entities:
            value = store.get(entity)
            if value is not None:
                assert isinstance(value, component_type)
                yield entity, value

    @overload
    def query(self, c1: type[C1], /) -> Iterator[tuple[Entity, tuple[C1]]]: ...
    @overload
    def query(
        self, c1: type[C1], c2: type[C2], /
    ) -> Iterator[tuple[Entity, tuple[C1, C2]]]: ...
    @overload
    def query(
        self, c1: type[C1], c2: type[C2], c3: type[C3], /
    ) -> Iterator[tuple[Entity, tuple[C1, C2, C3]]]: ...
    @overload
    def query(
        self, c1: type[C1], c2: type[C2], c3: type[C3], c4: type[C4], /
    ) -> Iterator[tuple[Entity, tuple[C1, C2, C3, C4]]]: ...

    def query(
        self, *component_types: type
    ) -> Iterator[tuple[Entity, tuple[object, ...]]]:
        """Iterate ``(entity, components)`` for entities having *all* the types.

        Iteration follows spawn order, which is stable and deterministic.
        """
        stores = [self._components.get(ct, {}) for ct in component_types]
        for entity in self._entities:
            if all(entity in store for store in stores):
                yield entity, tuple(store[entity] for store in stores)

    # -- stepping -----------------------------------------------------------

    def step(self, dt: float) -> None:
        """Advance one fixed simulation step: run systems, then drain events."""
        self.systems.update(self, dt)
        self.events.drain()


__all__ = ["World"]
