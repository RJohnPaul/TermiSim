"""Particle fountain: pooled particles driven by the engine, drawn with braille.

A water-fountain emitter spraying up and arcing back down under gravity, rendered
through the camera. Demonstrates the particle subsystem + the engine loop.

Run::

    python examples/particle_fountain.py            # live animation in a terminal
    python examples/particle_fountain.py --static   # render one frame instead

Animation is the default in an interactive terminal; ``--animate`` forces it even
when stdout is not detected as a TTY, ``--static`` forces a single frame.
"""

from __future__ import annotations

import sys

from termsim.engine import Engine
from termsim.math import Transform, Vector2
from termsim.particles import ParticleSystem, fountain, render_particles
from termsim.renderer import BrailleBackend

COLS, ROWS = 60, 26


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
    engine.add_system(ParticleSystem())

    # Emit from the bottom-center of the world (camera is centered on origin).
    emitter = fountain()
    engine.world.spawn(
        Transform(position=Vector2(0.0, engine.canvas.pixel_height / 2.0 - 2.0)),
        emitter,
    )

    def draw_particles(eng: Engine) -> None:
        render_particles(eng.world, eng.camera, eng.canvas)

    if animate:
        engine.run(duration=15.0, target_fps=60, on_frame=draw_particles)
        return

    for _ in range(180):
        engine.step(1.0 / 60.0)
    engine.canvas.clear()
    render_particles(engine.world, engine.camera, engine.canvas)
    print(engine.canvas.compose().to_text())
    print(f"\n{COLS}x{ROWS} cells — {emitter.live_count} live particles")


if __name__ == "__main__":
    main()
