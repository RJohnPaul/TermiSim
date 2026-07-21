"""Galaxy: stars on real orbits around a black hole, with glowing trails.

A central-force gravity demo — the "space vibe" wallpaper. Every star is a rigid
body pulled toward a singularity by a softened inverse-square law
(``a = GM / (r² + ε²)``), given just enough sideways velocity at spawn to fall
into a stable orbit. Inner stars whip around fast, outer ones drift — exactly the
differential rotation that smears a galaxy into a spiral. Each star drags a
fading comet trail, and the accretion ring glows at the center.

The physics here is *not* the usual constant gravity: a custom ``Galaxy`` system
applies a per-star attraction toward the core each step, and the engine's
``PhysicsSystem`` integrates it.

Run::

    python examples/galaxy_orbit.py            # live orbits in a terminal
    python examples/galaxy_orbit.py --static   # render one frame of the disk

Animation is the default in a real terminal; ``--animate`` forces it when stdout
is not a TTY, ``--static`` forces a single composited frame.
"""

from __future__ import annotations

import math
import sys

from termsim.ecs import Entity, World
from termsim.engine import Engine
from termsim.math import TAU, Rng, Transform, Vector2
from termsim.physics import PhysicsConfig, PhysicsSystem, RigidBody
from termsim.renderer import BrailleBackend, Color

COLS, ROWS = 84, 40

STAR_COUNT = 120
TRAIL_LEN = 20
G_MASS = 36000.0  # GM: sets orbital speed via v = sqrt(GM / r)
SOFTENING = 6.0

# Inner stars run hot and blue-white; the rim cools to magenta — a galaxy ramp.
_CORE_HUE = Color(180, 230, 255)
_RIM_HUE = Color(235, 90, 220)
_CORE_GLOW = Color(255, 190, 110)
_EVENT_HORIZON = Color(15, 8, 24)
_STAR_HEAD = Color(255, 255, 255)


class _Star:
    """One orbiting body: its entity, its tint, and its recent positions."""

    __slots__ = ("color", "entity", "trail")

    def __init__(self, entity: Entity, color: Color, start: Vector2) -> None:
        self.entity = entity
        self.color = color
        self.trail: list[Vector2] = [start.copy()]


class Galaxy:
    """Applies central gravity to every star and renders the disk + trails."""

    def __init__(self, center: Vector2, *, g_mass: float, softening: float) -> None:
        self.center = center
        self.g_mass = g_mass
        self.soft_sq = softening * softening
        self.stars: list[_Star] = []

    def populate(self, world: World, count: int) -> None:
        rng = world.rng
        for _ in range(count):
            radius = rng.uniform(11.0, 72.0)
            angle = rng.uniform(0.0, TAU)
            offset = Vector2.from_angle(angle, radius)
            position = self.center + offset
            # Tangential speed for a (slightly perturbed) circular orbit.
            speed = math.sqrt(self.g_mass / radius) * rng.uniform(0.86, 1.04)
            tangent = offset.normalized().perpendicular()
            body = RigidBody.dynamic(mass=rng.uniform(0.6, 1.4))
            body.velocity.copy_from(tangent * speed)
            shade = (radius - 11.0) / 61.0
            color = _CORE_HUE.blend(_RIM_HUE, shade)
            entity = world.spawn(Transform(position=position), body)
            self.stars.append(_Star(entity, color, position))

    def update(self, world: World, dt: float) -> None:
        gm = self.g_mass
        for star in self.stars:
            transform = world.try_get(star.entity, Transform)
            body = world.try_get(star.entity, RigidBody)
            if transform is None or body is None:
                continue
            to_center = self.center - transform.position
            dist_sq = to_center.length_squared() + self.soft_sq
            inv_dist = 1.0 / math.sqrt(dist_sq)
            accel = gm / dist_sq
            body.apply_force(to_center * (accel * body.mass * inv_dist))
            trail = star.trail
            trail.append(transform.position.copy())
            if len(trail) > TRAIL_LEN:
                del trail[0]

    def draw(self, engine: Engine) -> None:
        canvas = engine.canvas
        camera = engine.camera
        for star in self.stars:
            transform = engine.world.try_get(star.entity, Transform)
            if transform is None:
                continue
            self._draw_trail(canvas, camera, star)
            head = camera.world_to_screen(transform.position)
            canvas.set_pixel(round(head.x), round(head.y), _STAR_HEAD)
        self._draw_core(canvas, camera)

    def _draw_trail(self, canvas, camera, star: _Star) -> None:  # type: ignore[no-untyped-def]
        trail = star.trail
        count = len(trail)
        prev: tuple[int, int] | None = None
        for i, point in enumerate(trail):
            screen = camera.world_to_screen(point)
            current = (round(screen.x), round(screen.y))
            if prev is not None:
                fade = 0.12 + 0.88 * (i / count)
                canvas.draw_line(*prev, *current, star.color.scaled(fade))
            prev = current

    def _draw_core(self, canvas, camera) -> None:  # type: ignore[no-untyped-def]
        screen = camera.world_to_screen(self.center)
        cx, cy = round(screen.x), round(screen.y)
        canvas.draw_circle(cx, cy, 4, _CORE_GLOW.scaled(0.5))
        canvas.draw_circle(cx, cy, 3, _CORE_GLOW)
        canvas.draw_circle(cx, cy, 2, _EVENT_HORIZON, fill=True)


def build(engine: Engine) -> Galaxy:
    galaxy = Galaxy(Vector2.zero(), g_mass=G_MASS, softening=SOFTENING)
    galaxy.populate(engine.world, STAR_COUNT)
    engine.add_system(galaxy, name="galaxy")
    engine.add_system(
        PhysicsSystem(PhysicsConfig(gravity=Vector2.zero(), allow_sleeping=False))
    )
    return galaxy


def wants_animation() -> bool:
    """Animate by default in a real terminal; ``--animate``/``--static`` override."""
    if "--animate" in sys.argv:
        return True
    if "--static" in sys.argv:
        return False
    return sys.stdout.isatty()


def main() -> None:
    animate = wants_animation()
    stream = sys.stdout if animate else None
    world = World(rng=Rng(seed=42))
    engine = Engine(
        COLS, ROWS, backend=BrailleBackend(), world=world, stream=stream, dt=1.0 / 120.0
    )
    galaxy = build(engine)

    def draw(eng: Engine) -> None:
        galaxy.draw(eng)

    if animate:
        engine.run(duration=24.0, target_fps=60, on_frame=draw)
        return

    # Static: let the disk wind up so the trails are fully drawn out.
    for _ in range(420):
        engine.step(1.0 / 120.0)
    surface = engine.render_frame(draw)
    print(surface.to_text())
    print(f"\n{COLS}x{ROWS} cells via braille — {STAR_COUNT} stars orbiting a core 🌌")


if __name__ == "__main__":
    main()
