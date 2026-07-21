"""Physics-aware UI widgets and terminal input (Layer 5, application-facing).

Widgets whose motion is spring-driven rather than tween-driven, demonstrating the
engine's "physics for UI" premise. They draw to a renderer surface and advance
with ``update(dt)``. :mod:`termsim.ui.input` adds the read side of the terminal:
raw-mode keyboard input for interactive applications.
"""

from __future__ import annotations

from .input import RawTerminal, parse_keys
from .widgets import Button, Notification, draw_text

__all__ = ["Button", "Notification", "RawTerminal", "draw_text", "parse_keys"]
