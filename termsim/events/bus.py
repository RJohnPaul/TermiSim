"""A typed publish/subscribe event bus with deterministic dispatch.

Handlers subscribe to a concrete event *type* and are invoked in subscription
order (determinism). Two delivery modes are supported:

* :meth:`publish` — dispatch immediately (synchronous).
* :meth:`emit` + :meth:`drain` — queue now, dispatch later at a controlled point
  in the frame (so handlers never mutate state mid-iteration of a system).

The bus holds no global state; create one per :class:`~termsim.ecs.world.World`.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any, TypeVar

E = TypeVar("E")

Handler = Callable[[Any], None]


class EventBus:
    """Routes events to type-keyed handlers, immediately or via a queue."""

    __slots__ = ("_handlers", "_queue")

    def __init__(self) -> None:
        self._handlers: dict[type, list[Handler]] = {}
        self._queue: list[object] = []

    def subscribe(self, event_type: type[E], handler: Callable[[E], None]) -> None:
        """Register ``handler`` for events of exactly ``event_type``."""
        self._handlers.setdefault(event_type, []).append(handler)

    def unsubscribe(self, event_type: type[E], handler: Callable[[E], None]) -> None:
        """Remove a previously registered handler (no error if absent)."""
        handlers = self._handlers.get(event_type)
        if handlers and handler in handlers:
            handlers.remove(handler)

    def publish(self, event: object) -> None:
        """Dispatch ``event`` to its handlers immediately, in subscribe order."""
        for handler in self._handlers.get(type(event), ()):
            handler(event)

    def emit(self, event: object) -> None:
        """Queue ``event`` for later dispatch by :meth:`drain`."""
        self._queue.append(event)

    def drain(self) -> int:
        """Dispatch and clear all queued events; return how many were sent.

        Events queued *during* draining are processed too (FIFO), so a handler
        may emit follow-up events safely.
        """
        dispatched = 0
        while self._queue:
            batch = self._queue
            self._queue = []
            for event in batch:
                self.publish(event)
                dispatched += 1
        return dispatched

    def clear(self) -> None:
        """Drop all handlers and queued events."""
        self._handlers.clear()
        self._queue.clear()


__all__ = ["EventBus"]
