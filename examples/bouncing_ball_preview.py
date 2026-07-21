"""Foundation preview: a deterministic bouncing ball, drawn as ASCII.

This example uses *only* the implemented ``termsim.math`` layer plus a throwaway
ASCII grid, to demonstrate that the foundation already supports a real
simulation: vector integration, gravity, wall restitution, and the fixed
timestep + accumulator loop the full engine will use.

Sub-cell rendering (half-block / braille), the ECS, and the real physics solver
arrive in later phases; here we keep the drawing dead simple on purpose.

Run::

    python examples/bouncing_ball_preview.py            # animate in a terminal
    python examples/bouncing_ball_preview.py --static   # composite trajectory frame

Animation is the default in an interactive terminal; ``--static`` forces the
single composite frame (also used automatically when output is piped).
"""

from __future__ import annotations

import sys
import time

from termsim.math import Vector2, clamp

# -- simulation parameters (no magic numbers buried in the loop) -----------
WORLD_WIDTH = 80.0
WORLD_HEIGHT = 24.0
GRAVITY = Vector2(0.0, 40.0)  # +y points down, in cells/second^2
RESTITUTION = 0.82  # energy kept on each bounce
FIXED_DT = 1.0 / 120.0  # deterministic physics step
DURATION = 6.0  # seconds to simulate
GRID_W = 80
GRID_H = 24


def step(position: Vector2, velocity: Vector2, dt: float) -> None:
    """Advance one fixed step with gravity and box-wall restitution, in place."""
    velocity.add_scaled_(GRAVITY, dt)
    position.add_scaled_(velocity, dt)

    if position.x < 0.0:
        position.x = 0.0
        velocity.x = -velocity.x * RESTITUTION
    elif position.x > WORLD_WIDTH:
        position.x = WORLD_WIDTH
        velocity.x = -velocity.x * RESTITUTION

    if position.y > WORLD_HEIGHT:
        position.y = WORLD_HEIGHT
        velocity.y = -velocity.y * RESTITUTION


def simulate() -> list[Vector2]:
    """Run the fixed-timestep loop and return the ball position each frame."""
    position = Vector2(8.0, 2.0)
    velocity = Vector2(26.0, 0.0)
    frames: list[Vector2] = [position.copy()]
    elapsed = 0.0
    while elapsed < DURATION:
        step(position, velocity, FIXED_DT)
        frames.append(position.copy())
        elapsed += FIXED_DT
    return frames


def _cell(position: Vector2) -> tuple[int, int]:
    col = int(clamp(position.x / WORLD_WIDTH * (GRID_W - 1), 0, GRID_W - 1))
    row = int(clamp(position.y / WORLD_HEIGHT * (GRID_H - 1), 0, GRID_H - 1))
    return col, row


def render(frames: list[Vector2], head: int) -> str:
    """Draw the trajectory up to ``head`` with a fading trail and the ball head."""
    grid = [[" "] * GRID_W for _ in range(GRID_H)]
    trail = frames[: head + 1]
    for position in trail[:-1]:
        col, row = _cell(position)
        grid[row][col] = "." if grid[row][col] == " " else "o"
    col, row = _cell(trail[-1])
    grid[row][col] = "O"
    border = "+" + "-" * GRID_W + "+"
    body = "\n".join("|" + "".join(line) + "|" for line in grid)
    return f"{border}\n{body}\n{border}"


def wants_animation() -> bool:
    """Animate by default in a real terminal; ``--animate``/``--static`` override."""
    if "--animate" in sys.argv:
        return True
    if "--static" in sys.argv:
        return False
    return sys.stdout.isatty()


def main() -> None:
    frames = simulate()
    if not wants_animation():
        print(render(frames, len(frames) - 1))
        print(f"\n{len(frames)} fixed steps @ {1 / FIXED_DT:.0f} Hz (deterministic)")
        return
    sys.stdout.write("\x1b[?25l")  # hide cursor
    try:
        for head in range(len(frames)):
            sys.stdout.write("\x1b[H\x1b[2J")  # cursor home + clear
            sys.stdout.write(render(frames, head))
            sys.stdout.flush()
            time.sleep(FIXED_DT)
    finally:
        sys.stdout.write("\x1b[?25h")  # show cursor
        sys.stdout.flush()


if __name__ == "__main__":
    main()
