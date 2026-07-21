"""The interactive terminal animation builder (Layer 5 application).

Run ``python -m termsim.builder`` in a terminal to open an editor: place
circles, boxes, and text on a braille stage, scrub a timeline, and keyframe
position, size, and color with any of the engine's easings. Projects save as
JSON and export as standalone Python scripts that replay through
:func:`play` — build interactively, share as code.

The pieces are importable on their own: :class:`Project` and friends are the
pure document model, :func:`compose_frame` renders it at a time, and
:class:`BuilderApp` is the editor with a headless-testable core.
"""

from __future__ import annotations

from .app import BuilderApp
from .export import script_source, write_script
from .model import KINDS, Item, ItemState, Keyframe, Project, color_to_hex
from .player import play
from .render import compose_frame

__all__ = [
    "KINDS",
    "BuilderApp",
    "Item",
    "ItemState",
    "Keyframe",
    "Project",
    "color_to_hex",
    "compose_frame",
    "play",
    "script_source",
    "write_script",
]
