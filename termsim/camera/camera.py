"""The camera: world <-> screen mapping plus follow, zoom, and shake.

The camera maps world coordinates to the renderer's *pixel* space (the
sub-cell grid of a :class:`~termsim.renderer.canvas.Canvas`). Shake is driven by
coherent noise rather than raw randomness, so it reads as a smooth tremor and is
fully deterministic.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from termsim.math import Vector2, perlin


@dataclass(slots=True)
class Camera:
    """A 2D camera centered on ``position`` looking at a pixel viewport."""

    viewport_width: int
    viewport_height: int
    position: Vector2 = field(default_factory=Vector2.zero)
    zoom: float = 1.0
    rotation: float = 0.0
    _shake_intensity: float = 0.0
    _shake_decay: float = 4.0
    _time: float = 0.0

    @property
    def _center(self) -> Vector2:
        return Vector2(self.viewport_width * 0.5, self.viewport_height * 0.5)

    @property
    def _shake_offset(self) -> Vector2:
        if self._shake_intensity <= 0.0:
            return Vector2.zero()
        # Two decorrelated noise channels sampled along time.
        return (
            Vector2(
                perlin(self._time * 13.0, 0.0),
                perlin(0.0, self._time * 13.0),
            )
            * self._shake_intensity
        )

    def world_to_screen(self, world: Vector2) -> Vector2:
        """Map a world point to pixel coordinates on the viewport."""
        relative = (world - self.position).rotated(-self.rotation)
        return relative * self.zoom + self._center + self._shake_offset

    def screen_to_world(self, screen: Vector2) -> Vector2:
        """Map a pixel coordinate back to world space (inverse of the above)."""
        relative = (screen - self._center - self._shake_offset) * (1.0 / self.zoom)
        return relative.rotated(self.rotation) + self.position

    def follow(self, target: Vector2, dt: float, smoothing: float = 8.0) -> None:
        """Ease the camera toward ``target`` (higher ``smoothing`` = snappier)."""
        if smoothing <= 0.0:
            self.position.copy_from(target)
            return
        # Frame-rate independent exponential smoothing.
        alpha = 1.0 - pow(2.718281828459045, -smoothing * dt)
        self.position += (target - self.position) * alpha

    def add_shake(self, intensity: float) -> None:
        """Add to the current shake intensity (in pixels)."""
        self._shake_intensity += intensity

    def update(self, dt: float) -> None:
        """Advance shake decay; call once per frame."""
        self._time += dt
        if self._shake_intensity > 0.0:
            self._shake_intensity = max(
                0.0, self._shake_intensity - self._shake_decay * dt
            )

    def is_visible(self, screen: Vector2, margin: float = 0.0) -> bool:
        """True if a pixel coordinate lies within the viewport (plus margin)."""
        return (
            -margin <= screen.x < self.viewport_width + margin
            and -margin <= screen.y < self.viewport_height + margin
        )


__all__ = ["Camera"]
