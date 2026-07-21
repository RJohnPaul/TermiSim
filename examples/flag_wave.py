"""Flag wave: a mass-spring cloth rippling in procedural wind.

A real cloth simulation — a grid of point masses wired together with distance
constraints (structural + shear), pinned along the pole edge and solved with the
engine's position-based ``ConstraintSystem``. A custom wind field driven by
Perlin noise pushes a traveling ripple down the flag (stronger toward the free
edge), so it flutters instead of just sagging. The mesh is shaded with a
vaporwave gradient.

Three systems run in order each step: wind applies forces, ``PhysicsSystem``
integrates, then ``ConstraintSystem`` snaps the weave back taut.

Run::

    python examples/flag_wave.py            # live flutter in a terminal
    python examples/flag_wave.py --static   # render one billowing frame

Animation is the default in a real terminal; ``--animate`` forces it when stdout
is not a TTY, ``--static`` forces a single composited frame.
"""

from __future__ import annotations

import sys

from termsim.constraints import ConstraintSystem, DistanceJoint, PinJoint
from termsim.ecs import Entity, World
from termsim.engine import Engine
from termsim.math import Transform, Vector2, perlin
from termsim.physics import PhysicsConfig, PhysicsSystem, RigidBody
from termsim.renderer import BrailleBackend, Color

COLS, ROWS = 80, 40

NX, NY = 16, 11  # cloth resolution (columns x rows)
SPACING = 7.0  # rest distance between neighbors, in sub-pixels
NODE_MASS = 0.4
SOLVER_ITERATIONS = 6

BASE_WIND = 10.0  # steady breeze that keeps the flag streaming out (+x)
GUST = 7.0  # noisy horizontal gusting
RIPPLE = 26.0  # vertical flutter amplitude at the free edge

# Vaporwave gradient across the flag (pole -> free edge).
_POLE_HUE = Color(255, 92, 170)
_EDGE_HUE = Color(96, 210, 255)
_POLE = Color(220, 225, 235)


class Flag:
    """Builds a pinned cloth, drives it with wind, and draws the weave."""

    def __init__(self) -> None:
        self.nodes: list[list[Entity]] = []
        self._time = 0.0

    def build(self, world: World) -> None:
        # Center the flag on the origin (the camera looks at world (0, 0)).
        origin = Vector2(-(NX - 1) * SPACING * 0.5, -(NY - 1) * SPACING * 0.5)
        for i in range(NX):
            column: list[Entity] = []
            for j in range(NY):
                position = origin + Vector2(i * SPACING, j * SPACING)
                entity = world.spawn(
                    Transform(position=position),
                    RigidBody.dynamic(mass=NODE_MASS, linear_damping=0.9),
                )
                if i == 0:  # pin the whole pole edge
                    world.spawn(PinJoint(entity, position.copy(), 0.0))
                column.append(entity)
            self.nodes.append(column)
        self._wire(world)

    def _wire(self, world: World) -> None:
        diag = SPACING * 1.4142135623730951
        for i in range(NX):
            for j in range(NY):
                here = self.nodes[i][j]
                if i + 1 < NX:  # structural: horizontal
                    world.spawn(DistanceJoint(here, self.nodes[i + 1][j], SPACING))
                if j + 1 < NY:  # structural: vertical
                    world.spawn(DistanceJoint(here, self.nodes[i][j + 1], SPACING))
                if i + 1 < NX and j + 1 < NY:  # shear: both cell diagonals
                    world.spawn(DistanceJoint(here, self.nodes[i + 1][j + 1], diag))
                    world.spawn(
                        DistanceJoint(self.nodes[i][j + 1], self.nodes[i + 1][j], diag)
                    )

    def update(self, world: World, dt: float) -> None:
        self._time += dt
        t = self._time
        for i in range(1, NX):  # skip the pinned pole column
            edge = i / (NX - 1)
            column = self.nodes[i]
            for j in range(NY):
                body = world.try_get(column[j], RigidBody)
                if body is None:
                    continue
                gust = perlin(t * 0.7 + i * 0.22, j * 0.3)
                ripple = perlin(i * 0.42 - t * 1.9, j * 0.22 + 11.0)
                fx = BASE_WIND + gust * GUST
                fy = ripple * RIPPLE * edge
                body.apply_force(Vector2(fx, fy))

    def draw(self, engine: Engine) -> None:
        canvas = engine.canvas
        camera = engine.camera
        world = engine.world
        # Project every node once into integer screen pixels.
        grid = [
            [
                camera.world_to_screen(self._pos(world, self.nodes[i][j]))
                for j in range(NY)
            ]
            for i in range(NX)
        ]
        pixels = [[(round(p.x), round(p.y)) for p in column] for column in grid]
        for i in range(NX):
            tint = _POLE_HUE.blend(_EDGE_HUE, i / (NX - 1))
            for j in range(NY):
                hx, hy = pixels[i][j]
                if i + 1 < NX:
                    rx, ry = pixels[i + 1][j]
                    canvas.draw_line(hx, hy, rx, ry, tint)
                if j + 1 < NY:
                    dx, dy = pixels[i][j + 1]
                    canvas.draw_line(hx, hy, dx, dy, tint)
        for j in range(NY):  # bold the pinned pole edge
            px, py = pixels[0][j]
            canvas.set_pixel(px, py, _POLE)

    @staticmethod
    def _pos(world: World, entity: Entity) -> Vector2:
        transform = world.try_get(entity, Transform)
        return transform.position if transform is not None else Vector2.zero()


def build(engine: Engine) -> Flag:
    flag = Flag()
    flag.build(engine.world)
    engine.add_system(flag, name="wind")
    engine.add_system(
        PhysicsSystem(PhysicsConfig(gravity=Vector2(0.0, 7.0), allow_sleeping=False))
    )
    engine.add_system(ConstraintSystem(iterations=SOLVER_ITERATIONS))
    return flag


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
    engine = Engine(COLS, ROWS, backend=BrailleBackend(), stream=stream, dt=1.0 / 60.0)
    flag = build(engine)

    def draw(eng: Engine) -> None:
        flag.draw(eng)

    if animate:
        engine.run(duration=22.0, target_fps=60, on_frame=draw)
        return

    for _ in range(260):
        engine.step(1.0 / 60.0)
    surface = engine.render_frame(draw)
    print(surface.to_text())
    print(f"\n{COLS}x{ROWS} cells via braille — {NX}x{NY} cloth in the wind 🏴")


if __name__ == "__main__":
    main()
