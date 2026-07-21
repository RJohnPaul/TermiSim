"""Tweens, timelines, and the tween manager.

A :class:`Tween` interpolates a scalar from ``start`` to ``end`` over a duration,
shaping the curve with an easing and pushing each value to a ``setter`` callback
(Python has no pointers, so callbacks are how we animate arbitrary fields).
:class:`Timeline` sequences tweens; :class:`Tweener` owns the active set and
advances them each frame, dropping finished ones.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from termsim.math import clamp01, lerp

from .easing import Easing, linear


@dataclass(slots=True)
class Tween:
    """Animates a scalar via a setter callback over ``duration`` seconds."""

    setter: Callable[[float], None]
    start: float
    end: float
    duration: float
    easing: Easing = linear
    delay: float = 0.0
    on_complete: Callable[[], None] | None = None
    elapsed: float = 0.0
    done: bool = False

    def update(self, dt: float) -> bool:
        """Advance by ``dt`` and apply the current value; return :attr:`done`."""
        if self.done:
            return True
        self.elapsed += dt
        active = self.elapsed - self.delay
        if active < 0.0:
            return False
        progress = clamp01(active / self.duration) if self.duration > 0.0 else 1.0
        self.setter(lerp(self.start, self.end, self.easing(progress)))
        if progress >= 1.0:
            self.done = True
            if self.on_complete is not None:
                self.on_complete()
        return self.done

    @property
    def total_duration(self) -> float:
        """Delay plus duration — when this tween finishes."""
        return self.delay + self.duration


class Timeline:
    """Plays tweens at scheduled offsets; sequential by default."""

    __slots__ = ("_cursor", "_entries", "_time")

    def __init__(self) -> None:
        self._entries: list[tuple[float, Tween]] = []
        self._time = 0.0
        self._cursor = 0.0

    def add(self, tween: Tween, at: float | None = None) -> Timeline:
        """Schedule ``tween`` at ``at`` seconds (or after the previous one)."""
        start = self._cursor if at is None else at
        self._entries.append((start, tween))
        self._cursor = max(self._cursor, start + tween.total_duration)
        return self

    def update(self, dt: float) -> bool:
        """Advance the timeline; return True once every tween has finished."""
        self._time += dt
        all_done = True
        for start, tween in self._entries:
            if self._time < start:
                all_done = False
                continue
            if not tween.update(dt if self._time - dt >= start else self._time - start):
                all_done = False
        return all_done

    @property
    def duration(self) -> float:
        """Total length of the timeline."""
        return self._cursor


class Tweener:
    """Owns and advances a set of active tweens."""

    __slots__ = ("_tweens",)

    def __init__(self) -> None:
        self._tweens: list[Tween] = []

    def add(self, tween: Tween) -> Tween:
        """Track ``tween`` and return it."""
        self._tweens.append(tween)
        return tween

    def to(
        self,
        setter: Callable[[float], None],
        start: float,
        end: float,
        duration: float,
        easing: Easing = linear,
    ) -> Tween:
        """Build, track, and return a tween in one call."""
        return self.add(Tween(setter, start, end, duration, easing))

    def update(self, dt: float) -> None:
        """Advance all tweens and drop the finished ones."""
        for tween in self._tweens:
            tween.update(dt)
        self._tweens = [t for t in self._tweens if not t.done]

    def clear(self) -> None:
        """Remove all tweens."""
        self._tweens.clear()

    def __len__(self) -> int:
        return len(self._tweens)


__all__ = ["Timeline", "Tween", "Tweener"]
