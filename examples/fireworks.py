"""Fireworks finale: a two-stage particle spectacle with screen shake.

This is the "it's giving New Year's Eve" demo. Rockets are real rigid bodies that
arc up under gravity trailing sparks; at the top of their arc each one *detonates*
into a radial burst of colored embers that fall and fade, and the camera kicks
with a little shake on every blast. Three subsystems cooperate in one loop:

* ``PhysicsSystem`` integrates the rockets (gravity + drag),
* a small ``FireworksShow`` director launches rockets and detonates them at apex,
* ``ParticleSystem`` drives both the rocket trails and the burst embers.

Run::

    python examples/fireworks.py            # live show in a terminal
    python examples/fireworks.py --static   # render one frame of the show

Animation is the default in a real terminal; ``--animate`` forces it when stdout
is not a TTY, ``--static`` forces a single composited frame.
"""

from __future__ import annotations

import sys

from termsim.ecs import Entity, World
from termsim.engine import Engine, Visual, VisualKind
from termsim.math import TAU, Rng, Transform, Vector2
from termsim.particles import ParticleEmitter, ParticleSystem, render_particles
from termsim.physics import PhysicsConfig, PhysicsSystem, RigidBody
from termsim.renderer import BrailleBackend, Color

COLS, ROWS = 80, 38

# A neon "Gen-Z" palette: (bright core, deep fade) per firework type.
PALETTES: list[tuple[Color, Color]] = [
    (Color(255, 70, 165), Color(120, 0, 80)),  # hot pink
    (Color(80, 230, 255), Color(0, 70, 160)),  # cyan
    (Color(185, 130, 255), Color(70, 20, 150)),  # ultraviolet
    (Color(140, 255, 150), Color(20, 120, 50)),  # lime
    (Color(255, 215, 95), Color(190, 80, 0)),  # gold
    (Color(255, 120, 90), Color(150, 20, 30)),  # coral
]

_DOWN = TAU / 4.0
_EMBER_FADE = Color(40, 40, 55)


class FireworksShow:
    """Launches rockets on a cadence and detonates them at the top of the arc."""

    def __init__(self, engine: Engine, *, interval: float = 0.5) -> None:
        self.camera = engine.camera
        self.interval = interval
        self.half_w = engine.canvas.pixel_width * 0.5
        self.ground = engine.canvas.pixel_height * 0.5
        self._timer = 0.0
        self._rockets: list[tuple[Entity, tuple[Color, Color]]] = []
        self._bursts: list[Entity] = []

    def update(self, world: World, dt: float) -> None:
        self._timer -= dt
        if self._timer <= 0.0:
            self._timer += self.interval
            self._launch(world)
        self._detonate_at_apex(world)
        self._reap_spent_bursts(world)

    def _launch(self, world: World) -> None:
        rng = world.rng
        palette = rng.pick(PALETTES)
        core, _fade = palette
        body = RigidBody.dynamic(mass=1.0, linear_damping=0.08)
        body.velocity.set(rng.uniform(-7.0, 7.0), -rng.uniform(48.0, 64.0))
        trail = ParticleEmitter(
            rate=110.0,
            lifetime=(0.18, 0.42),
            speed=(2.0, 8.0),
            direction=_DOWN,
            spread=TAU / 5.0,
            gravity=Vector2(0.0, 12.0),
            drag=1.4,
            start_color=core,
            end_color=_EMBER_FADE,
            size=1.0,
            max_particles=80,
        )
        start_x = rng.uniform(-self.half_w * 0.72, self.half_w * 0.72)
        entity = world.spawn(
            Transform(position=Vector2(start_x, self.ground - 2.0)),
            body,
            Visual(kind=VisualKind.POINT, color=core),
            trail,
        )
        self._rockets.append((entity, palette))

    def _detonate_at_apex(self, world: World) -> None:
        still_rising: list[tuple[Entity, tuple[Color, Color]]] = []
        for entity, palette in self._rockets:
            body = world.try_get(entity, RigidBody)
            transform = world.try_get(entity, Transform)
            if body is None or transform is None:
                continue
            # Detonate as the upward velocity bleeds away near the apex.
            if body.velocity.y >= -3.0:
                self._burst(world, transform.position, palette)
                world.despawn(entity)
            else:
                still_rising.append((entity, palette))
        self._rockets = still_rising

    def _burst(
        self, world: World, position: Vector2, palette: tuple[Color, Color]
    ) -> None:
        core, fade = palette
        count = world.rng.randint(80, 130)
        embers = ParticleEmitter(
            rate=0.0,
            lifetime=(0.7, 1.5),
            speed=(14.0, 36.0),
            direction=0.0,
            spread=TAU,
            gravity=Vector2(0.0, 15.0),
            drag=0.9,
            start_color=core,
            end_color=fade,
            size=1.0,
            max_particles=count + 8,
            emitting=False,
        )
        embers.emit_burst(count)
        entity = world.spawn(Transform(position=position.copy()), embers)
        self._bursts.append(entity)
        self.camera.add_shake(2.6)

    def _reap_spent_bursts(self, world: World) -> None:
        active: list[Entity] = []
        for entity in self._bursts:
            emitter = world.try_get(entity, ParticleEmitter)
            if emitter is None:
                continue
            # Keep until the queued burst has spawned *and* every ember has died.
            if emitter.pending_burst > 0 or emitter.particles:
                active.append(entity)
            else:
                world.despawn(entity)
        self._bursts = active


def build(engine: Engine) -> FireworksShow:
    """Wire the physics, director, and particle systems into the engine."""
    engine.add_system(
        PhysicsSystem(PhysicsConfig(gravity=Vector2(0.0, 18.0), allow_sleeping=False))
    )
    show = FireworksShow(engine)
    engine.add_system(show, name="fireworks")
    engine.add_system(ParticleSystem())
    return show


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
    world = World(rng=Rng(seed=2025))
    engine = Engine(
        COLS, ROWS, backend=BrailleBackend(), world=world, stream=stream, dt=1.0 / 120.0
    )
    build(engine)

    def draw(eng: Engine) -> None:
        render_particles(eng.world, eng.camera, eng.canvas)

    if animate:
        engine.run(duration=20.0, target_fps=60, on_frame=draw)
        return

    # Static: fast-forward into the middle of the show, then composite one frame.
    for _ in range(640):
        engine.step(1.0 / 120.0)
    surface = engine.render_frame(draw)
    print(surface.to_text())
    print(f"\n{COLS}x{ROWS} cells via braille — fireworks finale 🎆")


if __name__ == "__main__":
    main()
