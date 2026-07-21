"""Typed event bus (Layer 2, core).

Decouples subsystems: producers publish typed events, consumers subscribe.
Dispatch order is deterministic (subscription order); delivery is either
immediate (:meth:`EventBus.publish`) or deferred (:meth:`EventBus.emit` then
:meth:`EventBus.drain`).
"""

from __future__ import annotations

from .bus import EventBus
from .event import (
    CollisionEvent,
    KeyEvent,
    MouseEvent,
    ResizeEvent,
    TickEvent,
    TimerEvent,
    TriggerEvent,
)

__all__ = [
    "CollisionEvent",
    "EventBus",
    "KeyEvent",
    "MouseEvent",
    "ResizeEvent",
    "TickEvent",
    "TimerEvent",
    "TriggerEvent",
]
