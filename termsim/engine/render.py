"""The render bridge: draw a world's visuals through a camera onto a canvas.

This is the one place that couples the ECS to the renderer. It reads
``Transform`` + :class:`Visual` components, projects each entity with the camera,
and issues canvas draw calls. Off-screen entities are skipped cheaply.
"""

from __future__ import annotations

from termsim.camera import Camera
from termsim.ecs import World
from termsim.math import Transform, Vector2
from termsim.renderer import Canvas

from .visual import Visual, VisualKind


def render_world(
    world: World,
    camera: Camera,
    canvas: Canvas,
    *,
    clear: bool = True,
) -> None:
    """Draw every ``Transform`` + ``Visual`` entity onto ``canvas``."""
    if clear:
        canvas.clear()
    for _entity, (transform, visual) in world.query(Transform, Visual):
        screen = camera.world_to_screen(transform.position)
        if not camera.is_visible(screen, margin=16.0):
            continue
        sx = round(screen.x)
        sy = round(screen.y)
        if visual.kind is VisualKind.CIRCLE:
            radius = max(1, round(visual.radius * camera.zoom))
            canvas.draw_circle(sx, sy, radius, visual.color, fill=visual.filled)
        elif visual.kind is VisualKind.BOX:
            width = max(1, round(visual.size[0] * camera.zoom))
            height = max(1, round(visual.size[1] * camera.zoom))
            canvas.draw_rect(
                sx - width // 2,
                sy - height // 2,
                width,
                height,
                visual.color,
                fill=visual.filled,
            )
        else:  # POINT
            canvas.set_pixel(sx, sy, visual.color)


def world_bounds_center(world: World) -> Vector2:
    """Return the average position of all transforms (handy for auto-framing)."""
    total = Vector2.zero()
    count = 0
    for _entity, transform in world.view(Transform):
        total += transform.position
        count += 1
    if count == 0:
        return Vector2.zero()
    return total * (1.0 / count)


__all__ = ["render_world", "world_bounds_center"]
