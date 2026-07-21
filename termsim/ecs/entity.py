"""The entity handle.

An entity is just an opaque integer id — it owns no data and has no behavior.
All state lives in components, all logic in systems. ``NewType`` gives us a
distinct static type without any runtime overhead.
"""

from __future__ import annotations

from typing import NewType

Entity = NewType("Entity", int)

__all__ = ["Entity"]
