"""Draw a world's particles through a camera onto a canvas.

Separate from the engine's main render bridge so particle drawing is opt-in: call
it after :func:`termsim.engine.render_world` to layer particles on top. Each
particle's color is interpolated from the emitter's start to end color by age.
"""

from __future__ import annotations

from termsim.camera import Camera
from termsim.ecs import World
from termsim.math import Transform
from termsim.renderer import Canvas

from .emitter import ParticleEmitter


def render_particles(world: World, camera: Camera, canvas: Canvas) -> None:
    """Draw every live particle of every emitter onto ``canvas``."""
    for _entity, (_transform, emitter) in world.query(Transform, ParticleEmitter):
        for particle in emitter.particles:
            if not particle.alive:
                continue
            screen = camera.world_to_screen(particle.position)
            if not camera.is_visible(screen, margin=4.0):
                continue
            color = emitter.start_color.blend(emitter.end_color, particle.age_fraction)
            sx = round(screen.x)
            sy = round(screen.y)
            if particle.size <= 1.0:
                canvas.set_pixel(sx, sy, color)
            else:
                radius = max(1, round(particle.size * camera.zoom))
                canvas.draw_circle(sx, sy, radius, color, fill=True)


__all__ = ["render_particles"]
