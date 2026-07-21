"""Physics-aware UI widgets.

Small, self-contained widgets that demonstrate the engine's "physics for UI"
premise: their motion is driven by springs (from ``termsim.math``) rather than
fixed-duration tweens, so they feel alive. They draw onto a
:class:`~termsim.renderer.surface.Surface` and are framework-light — advance them
with ``update(dt)`` from any loop.
"""

from __future__ import annotations

from collections.abc import Callable

from termsim.math import Spring, Vector2, Vector2Spring
from termsim.renderer import Color, Surface


def draw_text(
    surface: Surface,
    x: int,
    y: int,
    text: str,
    fg: Color | None = None,
    bg: Color | None = None,
) -> None:
    """Write ``text`` onto ``surface`` starting at ``(x, y)`` (clipped)."""
    for offset, char in enumerate(text):
        surface.set_char(x + offset, y, char, fg, bg)


class Notification:
    """A toast that springs in from off-screen, holds, then springs back out."""

    __slots__ = (
        "_dismissing",
        "_home",
        "_offscreen",
        "_spring",
        "_timer",
        "bg",
        "done",
        "fg",
        "hold",
        "text",
    )

    def __init__(
        self,
        text: str,
        home: Vector2,
        offscreen: Vector2,
        *,
        hold: float = 2.0,
        fg: Color | None = None,
        bg: Color | None = None,
    ) -> None:
        self.text = text
        self.hold = hold
        self.fg = fg
        self.bg = bg
        self._home = home.copy()
        self._offscreen = offscreen.copy()
        self._spring = Vector2Spring(
            stiffness=120.0, damping=18.0, value=offscreen.copy(), target=home.copy()
        )
        self._timer = 0.0
        self._dismissing = False
        self.done = False

    @property
    def position(self) -> Vector2:
        """Current (animated) position."""
        return self._spring.value

    def dismiss(self) -> None:
        """Begin sliding the notification back off-screen."""
        self._dismissing = True
        self._spring.target = self._offscreen.copy()

    def update(self, dt: float) -> None:
        """Advance the spring and the hold/dismiss state machine."""
        if self.done:
            return
        self._spring.update(dt)
        if not self._dismissing:
            if self._spring.value.distance_to(self._home) < 0.5:
                self._timer += dt
                if self._timer >= self.hold:
                    self.dismiss()
        elif self._spring.value.distance_to(self._offscreen) < 0.5:
            self.done = True

    def draw(self, surface: Surface) -> None:
        """Render the notification text at its current position."""
        pos = self._spring.value
        draw_text(
            surface, round(pos.x), round(pos.y), f" {self.text} ", self.fg, self.bg
        )


class Button:
    """A clickable button that "pops" via a spring when pressed."""

    __slots__ = ("_scale", "height", "label", "on_click", "width", "x", "y")

    def __init__(
        self,
        label: str,
        x: int,
        y: int,
        width: int,
        height: int = 3,
        on_click: Callable[[], None] | None = None,
    ) -> None:
        self.label = label
        self.x = x
        self.y = y
        self.width = width
        self.height = height
        self.on_click = on_click
        self._scale = Spring(stiffness=200.0, damping=12.0, value=1.0, target=1.0)

    @property
    def scale(self) -> float:
        """Current animated press scale (dips below 1 right after a press)."""
        return self._scale.value

    def contains(self, px: int, py: int) -> bool:
        """True if pixel/cell ``(px, py)`` is within the button bounds."""
        return (
            self.x <= px < self.x + self.width and self.y <= py < self.y + self.height
        )

    def press(self) -> None:
        """Trigger the press animation and fire ``on_click``."""
        self._scale.snap_to(0.7)
        self._scale.target = 1.0
        if self.on_click is not None:
            self.on_click()

    def click(self, px: int, py: int) -> bool:
        """If ``(px, py)`` hits the button, press it and return True."""
        if self.contains(px, py):
            self.press()
            return True
        return False

    def update(self, dt: float) -> None:
        """Advance the press spring."""
        self._scale.update(dt)

    def draw(self, surface: Surface, fg: Color | None = None) -> None:
        """Render a bordered box with the label centered."""
        top = "┌" + "─" * (self.width - 2) + "┐"
        bottom = "└" + "─" * (self.width - 2) + "┘"
        draw_text(surface, self.x, self.y, top, fg)
        draw_text(surface, self.x, self.y + self.height - 1, bottom, fg)
        for row in range(1, self.height - 1):
            draw_text(surface, self.x, self.y + row, "│", fg)
            draw_text(surface, self.x + self.width - 1, self.y + row, "│", fg)
        label = self.label[: self.width - 2]
        label_x = self.x + max(1, (self.width - len(label)) // 2)
        draw_text(surface, label_x, self.y + self.height // 2, label, fg)


__all__ = ["Button", "Notification", "draw_text"]
