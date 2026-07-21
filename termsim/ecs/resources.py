"""Typed singleton storage for world-global state.

Resources are the ECS answer to globals done right: one instance per type, owned
by a :class:`~termsim.ecs.world.World`, fetched by type. Use them for things
there is exactly one of — gravity settings, the active camera, a tile map.
"""

from __future__ import annotations

from typing import TypeVar

R = TypeVar("R")


class Resources:
    """A type-keyed store of single-instance values."""

    __slots__ = ("_store",)

    def __init__(self) -> None:
        self._store: dict[type, object] = {}

    def set(self, resource: object) -> None:
        """Store ``resource`` keyed by its concrete type (replacing any prior)."""
        self._store[type(resource)] = resource

    def get(self, resource_type: type[R]) -> R:
        """Return the resource of ``resource_type``.

        Raises:
            KeyError: if no such resource has been set.
        """
        value = self._store[resource_type]
        assert isinstance(value, resource_type)
        return value

    def try_get(self, resource_type: type[R]) -> R | None:
        """Return the resource of ``resource_type``, or ``None`` if unset."""
        value = self._store.get(resource_type)
        if value is None:
            return None
        assert isinstance(value, resource_type)
        return value

    def has(self, resource_type: type) -> bool:
        """True if a resource of ``resource_type`` is present."""
        return resource_type in self._store

    def remove(self, resource_type: type) -> None:
        """Drop the resource of ``resource_type`` (no error if absent)."""
        self._store.pop(resource_type, None)


__all__ = ["Resources"]
