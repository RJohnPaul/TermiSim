"""2D light sources and a light field for sampling illumination.

Lighting is approximated for the character grid: a :class:`LightField` sums the
contribution of point lights (with distance falloff) plus an ambient term, and
optionally tests coarse box occluders for a cheap hard-shadow approximation.
Drawing code calls :meth:`LightField.shade` to dim a base color by the local
illumination.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from termsim.math import AABB, Vector2, clamp01
from termsim.renderer import Color


@dataclass(slots=True)
class Light:
    """A point light with linear distance falloff to zero at ``radius``."""

    position: Vector2
    radius: float = 20.0
    intensity: float = 1.0
    color: Color = field(default_factory=lambda: Color(255, 255, 255))

    def contribution(self, point: Vector2) -> float:
        """Unoccluded intensity reaching ``point`` (0 outside the radius)."""
        distance = self.position.distance_to(point)
        if distance >= self.radius:
            return 0.0
        return self.intensity * (1.0 - distance / self.radius)


def _segment_hits_box(p0: Vector2, p1: Vector2, box: AABB) -> bool:
    """Slab test: does the segment ``p0``->``p1`` intersect ``box``?"""
    dx = p1.x - p0.x
    dy = p1.y - p0.y
    t_min = 0.0
    t_max = 1.0
    for origin, direction, lo, hi in (
        (p0.x, dx, box.min.x, box.max.x),
        (p0.y, dy, box.min.y, box.max.y),
    ):
        if abs(direction) < 1e-12:
            if origin < lo or origin > hi:
                return False
            continue
        inv = 1.0 / direction
        t1 = (lo - origin) * inv
        t2 = (hi - origin) * inv
        if t1 > t2:
            t1, t2 = t2, t1
        t_min = max(t_min, t1)
        t_max = min(t_max, t2)
        if t_min > t_max:
            return False
    return True


class LightField:
    """A collection of lights, ambient level, and occluders to sample."""

    __slots__ = ("_lights", "_occluders", "ambient", "ambient_color")

    def __init__(
        self, ambient: float = 0.1, ambient_color: Color | None = None
    ) -> None:
        self.ambient = ambient
        self.ambient_color = (
            ambient_color if ambient_color is not None else Color(255, 255, 255)
        )
        self._lights: list[Light] = []
        self._occluders: list[AABB] = []

    def add_light(self, light: Light) -> Light:
        """Register a light and return it."""
        self._lights.append(light)
        return light

    def add_occluder(self, box: AABB) -> None:
        """Register a box that casts shadows."""
        self._occluders.append(box)

    def clear(self) -> None:
        """Remove all lights and occluders (ambient is kept)."""
        self._lights.clear()
        self._occluders.clear()

    def _occluded(self, light: Light, point: Vector2) -> bool:
        return any(
            _segment_hits_box(point, light.position, box) for box in self._occluders
        )

    def sample(self, point: Vector2) -> float:
        """Total illumination at ``point``, clamped to ``[0, 1]``."""
        total = self.ambient
        for light in self._lights:
            if light.intensity <= 0.0:
                continue
            contribution = light.contribution(point)
            if contribution > 0.0 and not self._occluded(light, point):
                total += contribution
        return clamp01(total)

    def shade(self, base: Color, point: Vector2) -> Color:
        """Dim ``base`` by the illumination at ``point``."""
        return base.scaled(self.sample(point))


__all__ = ["Light", "LightField"]
