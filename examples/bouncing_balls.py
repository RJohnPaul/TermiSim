"""Bouncing balls: the full engine in ~50 lines.

Physics (gravity, circle/box collisions, restitution) + the ECS + sub-cell
braille rendering through the camera. This is the canonical "does it all work
together" demo.

Run::

    python examples/bouncing_balls.py            # live animation in a terminal
    python examples/bouncing_balls.py --static   # render one settled frame instead

Animation is the default in an interactive terminal; ``--static`` forces a single
frame (also used automatically when output is piped), and ``--animate`` forces
animation even when stdout is not detected as a TTY.
"""

from __future__ import annotations

import sys

from termsim.collisions import BoxCollider, CircleCollider
from termsim.engine import Engine, Visual, VisualKind
from termsim.math import Rng, Transform, Vector2
from termsim.physics import PhysicsConfig, PhysicsSystem, RigidBody
from termsim.renderer import BrailleBackend, Color

COLS, ROWS = 70, 30
BALL_COLORS = [
    Color(255, 90, 90),
    Color(90, 200, 255),
    Color(120, 255, 120),
    Color(255, 210, 80),
    Color(220, 120, 255),
]


def build(engine: Engine) -> None:
    """Populate the world with walls and a handful of bouncing balls."""
    world = engine.world
    engine.add_system(
        PhysicsSystem(PhysicsConfig(gravity=Vector2(0.0, 45.0), allow_sleeping=False))
    )

    # The camera spans the pixel viewport; center the world on it.
    half_w = engine.canvas.pixel_width / 2.0
    half_h = engine.canvas.pixel_height / 2.0

    # Floor and side walls as static boxes.
    world.spawn(
        Transform(position=Vector2(0.0, half_h)),
        RigidBody.static(restitution=0.6),
        BoxCollider(half_extents=Vector2(half_w, 2.0)),
    )
    for sign in (-1.0, 1.0):
        world.spawn(
            Transform(position=Vector2(sign * half_w, 0.0)),
            RigidBody.static(restitution=0.7),
            BoxCollider(half_extents=Vector2(2.0, half_h)),
        )

    rng = Rng(seed=7)
    for i in range(5):
        radius = rng.uniform(3.0, 6.0)
        body = RigidBody.dynamic(
            mass=radius, restitution=rng.uniform(0.6, 0.9), friction=0.2
        )
        body.velocity.set(rng.uniform(-20.0, 20.0), 0.0)
        start_x = rng.uniform(-half_w + 10.0, half_w - 10.0)
        world.spawn(
            Transform(position=Vector2(start_x, -half_h + 6.0)),
            body,
            CircleCollider(radius=radius),
            Visual(kind=VisualKind.CIRCLE, radius=radius, color=BALL_COLORS[i]),
        )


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
    engine = Engine(COLS, ROWS, backend=BrailleBackend(), stream=stream, dt=1.0 / 120.0)
    build(engine)
    if animate:
        engine.run(duration=12.0, target_fps=60)
        return
    engine.run_headless(steps=360, dt=1.0 / 120.0)
    print(engine.render_frame().to_text())
    print(
        f"\n{COLS}x{ROWS} cells via braille (2x4 sub-pixels) — {engine.world.count()} bodies"
    )


if __name__ == "__main__":
    main()
