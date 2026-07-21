"""The animation builder's document model: keyframed items in a project.

An :class:`Item` is a shape (circle, box, or text) whose properties are given
entirely by its :class:`Keyframe` list; there is no separate "base" state, so a
project file is nothing but keyframes and the model has one source of truth.
:meth:`Item.sample` interpolates between the bracketing keyframes with the
easing named on the *later* keyframe (the segment eases *into* it), which is
how animation tools conventionally attach curves.

Everything here is pure data plus math; the interactive editor
(:mod:`termsim.builder.app`) and the player build on it.
"""

from __future__ import annotations

import json
from bisect import insort
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from termsim.animation import EASINGS, linear
from termsim.math import lerp
from termsim.renderer import Color

#: Keyframes closer together than this are considered the same instant.
TIME_EPSILON = 1e-3

#: The shape kinds an item may have.
KINDS = ("circle", "box", "text")


def color_to_hex(color: Color) -> str:
    """Format ``color`` as ``"#rrggbb"`` (the model's JSON-friendly form)."""
    return f"#{color.r:02x}{color.g:02x}{color.b:02x}"


@dataclass(slots=True)
class Keyframe:
    """One item's full state at one instant, plus the easing into it."""

    time: float
    x: float
    y: float
    size: float
    color: str = "#4884ff"
    easing: str = "linear"


@dataclass(slots=True)
class ItemState:
    """An item's properties sampled at a point in time (colors resolved)."""

    x: float
    y: float
    size: float
    color: Color


@dataclass(slots=True)
class Item:
    """A keyframed shape. ``text`` is only meaningful for ``kind == "text"``."""

    kind: str
    name: str
    text: str = ""
    keyframes: list[Keyframe] = field(default_factory=list)

    def keyframe_at(self, time: float) -> Keyframe | None:
        """The keyframe within :data:`TIME_EPSILON` of ``time``, if any."""
        for kf in self.keyframes:
            if abs(kf.time - time) < TIME_EPSILON:
                return kf
        return None

    def set_keyframe(self, kf: Keyframe) -> Keyframe:
        """Insert ``kf`` in time order, replacing any keyframe at its instant."""
        existing = self.keyframe_at(kf.time)
        if existing is not None:
            self.keyframes.remove(existing)
        insort(self.keyframes, kf, key=lambda k: k.time)
        return kf

    def write_state(self, time: float, state: ItemState) -> Keyframe:
        """Record ``state`` at ``time``, updating the keyframe there if one exists.

        This is the editor's auto-key primitive: nudging an item at the playhead
        either edits the keyframe under it or creates a new one.
        """
        kf = self.keyframe_at(time)
        if kf is None:
            kf = Keyframe(time=time, x=state.x, y=state.y, size=state.size)
            insort(self.keyframes, kf, key=lambda k: k.time)
        else:
            kf.x, kf.y, kf.size = state.x, state.y, state.size
        kf.color = color_to_hex(state.color)
        return kf

    def remove_keyframe(self, time: float) -> bool:
        """Drop the keyframe at ``time``; refuse to remove the last one."""
        kf = self.keyframe_at(time)
        if kf is None or len(self.keyframes) <= 1:
            return False
        self.keyframes.remove(kf)
        return True

    def sample(self, time: float) -> ItemState:
        """Interpolate the item's state at ``time`` (clamped to its keyframes)."""
        kfs = self.keyframes
        if not kfs:
            raise ValueError(f"item {self.name!r} has no keyframes")
        if time <= kfs[0].time:
            return _state_of(kfs[0])
        if time >= kfs[-1].time:
            return _state_of(kfs[-1])
        after = next(i for i, kf in enumerate(kfs) if kf.time > time)
        a, b = kfs[after - 1], kfs[after]
        u = (time - a.time) / (b.time - a.time)
        eased = EASINGS.get(b.easing, linear)(u)
        return ItemState(
            x=lerp(a.x, b.x, eased),
            y=lerp(a.y, b.y, eased),
            size=lerp(a.size, b.size, eased),
            color=Color.from_hex(a.color).blend(Color.from_hex(b.color), eased),
        )


def _state_of(kf: Keyframe) -> ItemState:
    return ItemState(x=kf.x, y=kf.y, size=kf.size, color=Color.from_hex(kf.color))


@dataclass(slots=True)
class Project:
    """A stage (in cells) plus its animated items and playback settings."""

    name: str = "untitled"
    cols: int = 80
    rows: int = 21
    duration: float = 5.0
    fps: int = 30
    items: list[Item] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        """A JSON-ready dict; the inverse of :meth:`from_dict`."""
        return {
            "name": self.name,
            "cols": self.cols,
            "rows": self.rows,
            "duration": self.duration,
            "fps": self.fps,
            "items": [
                {
                    "kind": item.kind,
                    "name": item.name,
                    "text": item.text,
                    "keyframes": [
                        {
                            "time": kf.time,
                            "x": kf.x,
                            "y": kf.y,
                            "size": kf.size,
                            "color": kf.color,
                            "easing": kf.easing,
                        }
                        for kf in item.keyframes
                    ],
                }
                for item in self.items
            ],
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Project:
        """Rebuild a project from :meth:`to_dict` output (validating kinds)."""
        items: list[Item] = []
        for raw in data.get("items", []):
            kind = str(raw["kind"])
            if kind not in KINDS:
                raise ValueError(f"unknown item kind {kind!r}")
            item = Item(kind=kind, name=str(raw["name"]), text=str(raw.get("text", "")))
            for kf in raw.get("keyframes", []):
                item.keyframes.append(
                    Keyframe(
                        time=float(kf["time"]),
                        x=float(kf["x"]),
                        y=float(kf["y"]),
                        size=float(kf["size"]),
                        color=str(kf.get("color", "#4884ff")),
                        easing=str(kf.get("easing", "linear")),
                    )
                )
            item.keyframes.sort(key=lambda k: k.time)
            items.append(item)
        return cls(
            name=str(data.get("name", "untitled")),
            cols=int(data.get("cols", 80)),
            rows=int(data.get("rows", 21)),
            duration=float(data.get("duration", 5.0)),
            fps=int(data.get("fps", 30)),
            items=items,
        )

    def dumps(self) -> str:
        """Serialize to pretty-printed JSON."""
        return json.dumps(self.to_dict(), indent=2)

    @classmethod
    def loads(cls, text: str) -> Project:
        """Parse a project from JSON text."""
        return cls.from_dict(json.loads(text))

    def save(self, path: Path) -> None:
        """Write the project to ``path`` as JSON (with a trailing newline)."""
        path.write_text(self.dumps() + "\n", encoding="utf-8")

    @classmethod
    def load(cls, path: Path) -> Project:
        """Read a project previously written by :meth:`save`."""
        return cls.loads(path.read_text(encoding="utf-8"))


__all__ = [
    "KINDS",
    "TIME_EPSILON",
    "Item",
    "ItemState",
    "Keyframe",
    "Project",
    "color_to_hex",
]
