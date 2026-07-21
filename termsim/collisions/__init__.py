"""Colliders, collision filtering, and narrow-phase detection (Layer 3).

Shapes attached to entities, the layer/mask rules that decide which pairs
interact, and the routines that turn an overlapping pair into a
:class:`Contact`. The physics subsystem consumes these; rendering does not.
"""

from __future__ import annotations

from .collider import (
    ALL_LAYERS,
    DEFAULT_LAYER,
    BoxCollider,
    CircleCollider,
    ColliderBase,
    layers_interact,
)
from .contact import Contact
from .detection import detect

__all__ = [
    "ALL_LAYERS",
    "DEFAULT_LAYER",
    "BoxCollider",
    "CircleCollider",
    "ColliderBase",
    "Contact",
    "detect",
    "layers_interact",
]
