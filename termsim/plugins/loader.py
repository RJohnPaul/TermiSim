"""Plugin discovery and application.

Plugins are advertised through ``importlib.metadata`` entry points in the
``termsim.plugins`` group, so ``pip install termsim-fire`` is enough to make a
plugin discoverable. A plugin object may be:

* a callable ``register(registry)``,
* an object/class with a ``register(registry)`` method, or
* a class, which is instantiated (no args) and then applied.

:func:`load_plugins` discovers and applies everything in a group;
:func:`apply_plugin` applies a single already-loaded plugin (handy in tests).
"""

from __future__ import annotations

import inspect
from collections.abc import Iterable
from importlib import metadata

from .registry import Registry

#: Default entry-point group plugins advertise themselves under.
PLUGIN_GROUP = "termsim.plugins"


def apply_plugin(plugin: object, registry: Registry) -> None:
    """Apply a single plugin object to ``registry``.

    Raises:
        TypeError: if ``plugin`` exposes no usable registration entry point.
    """
    if inspect.isclass(plugin):
        plugin = plugin()
    register = getattr(plugin, "register", None)
    if callable(register):
        register(registry)
        return
    if callable(plugin):
        plugin(registry)
        return
    raise TypeError("plugin must be callable or expose a register(registry) method")


def discover_plugins(group: str = PLUGIN_GROUP) -> list[object]:
    """Load (but do not apply) every plugin object advertised under ``group``."""
    return [entry.load() for entry in metadata.entry_points(group=group)]


def load_plugins(
    registry: Registry,
    *,
    group: str = PLUGIN_GROUP,
    plugins: Iterable[object] | None = None,
) -> list[str]:
    """Apply plugins to ``registry`` and return their names.

    If ``plugins`` is given those objects are applied directly; otherwise plugins
    are discovered from the entry-point ``group``.
    """
    applied: list[str] = []
    if plugins is not None:
        for index, plugin in enumerate(plugins):
            apply_plugin(plugin, registry)
            applied.append(getattr(plugin, "name", f"plugin_{index}"))
        return applied
    for entry in metadata.entry_points(group=group):
        apply_plugin(entry.load(), registry)
        applied.append(entry.name)
    return applied


__all__ = ["PLUGIN_GROUP", "apply_plugin", "discover_plugins", "load_plugins"]
