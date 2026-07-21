"""The plugin registry.

A plugin extends the engine by registering things into a ``Registry``: component
types, systems, render backends, particle presets, or arbitrary named factories.
The registry is a plain object you create and pass — nothing here touches global
state, so multiple independent registries can coexist (e.g. in tests).
"""

from __future__ import annotations

from collections.abc import Callable
from typing import TypeVar

T = TypeVar("T")


def _register(store: dict[str, T], name: str, value: T) -> None:
    if name in store:
        raise ValueError(f"{name!r} is already registered")
    store[name] = value


class Registry:
    """Named extension points a plugin can populate."""

    __slots__ = ("backends", "components", "factories", "presets", "systems")

    def __init__(self) -> None:
        self.components: dict[str, type] = {}
        self.systems: dict[str, Callable[..., None]] = {}
        self.backends: dict[str, type] = {}
        self.presets: dict[str, Callable[[], object]] = {}
        self.factories: dict[str, Callable[..., object]] = {}

    def register_component(self, name: str, component_type: type) -> None:
        """Register a component type under ``name``."""
        _register(self.components, name, component_type)

    def register_system(self, name: str, system: Callable[..., None]) -> None:
        """Register a system (callable or object) under ``name``."""
        _register(self.systems, name, system)

    def register_backend(self, name: str, backend_type: type) -> None:
        """Register a render backend class under ``name``."""
        _register(self.backends, name, backend_type)

    def register_preset(self, name: str, factory: Callable[[], object]) -> None:
        """Register a particle/effect preset factory under ``name``."""
        _register(self.presets, name, factory)

    def register_factory(self, name: str, factory: Callable[..., object]) -> None:
        """Register an arbitrary named factory under ``name``."""
        _register(self.factories, name, factory)


__all__ = ["Registry"]
