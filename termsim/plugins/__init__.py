"""Plugin registry and discovery (Layer 5).

Third-party packages (e.g. ``termsim-fire``) extend the engine without core
changes. Discovery uses ``importlib.metadata`` entry points in the
``termsim.plugins`` group; a plugin populates a :class:`Registry` with
components, systems, render backends, presets, or factories.
"""

from __future__ import annotations

from .loader import (
    PLUGIN_GROUP,
    apply_plugin,
    discover_plugins,
    load_plugins,
)
from .registry import Registry

__all__ = [
    "PLUGIN_GROUP",
    "Registry",
    "apply_plugin",
    "discover_plugins",
    "load_plugins",
]
