"""Double pendulum: deterministic chaos with a rainbow tip-trail.

The double pendulum is *the* poster child for chaotic dynamics — two coupled
rods whose tip never retraces the same path. This renders one, integrated with
**RK4** (Runge-Kutta 4th order) on the exact equations of motion, so the energy
stays honest and the motion is the real thing, not a fudge. The lower bob paints
a fading rainbow ribbon as it whips around, which is what makes these so
hypnotic / "oddly satisfying" to watch.

It is fully deterministic: same start angles → same dance, every run. Change
``THETA1`` / ``THETA2`` by a hair and watch the trajectory diverge completely.

Run::

    python examples/double_pendulum.py            # live chaos in a terminal
    python examples/double_pendulum.py --static   # composite the traced ribbon

Animation is the default in a real terminal; ``--animate`` forces it when stdout
is not a TTY, ``--static`` forces a single composited frame.
"""

from __future__ import annotations

import math
import sys
import time

from termsim.renderer import BrailleBackend, Canvas, Color, TerminalRenderer

COLS, ROWS = 74, 44

# Pendulum parameters (lengths in sub-pixels, gravity in sub-pixels/s²).
M1, M2 = 1.0, 1.4
L1, L2 = 40.0, 40.0
GRAVITY = 110.0

# Start both rods raised high so there is plenty of energy to go chaotic.
THETA1 = 2.35
THETA2 = 2.62

FPS = 60
SUBSTEPS = 5
DT = 1.0 / (FPS * SUBSTEPS)
DURATION = 30.0
TRAIL_LEN = 260
STATIC_FRAMES = 900

State = tuple[float, float, float, float]  # (theta1, omega1, theta2, omega2)


def _hsv(hue: float, sat: float = 1.0, val: float = 1.0) -> Color:
    """Convert an HSV triple (each in ``[0, 1]``) to an RGB :class:`Color`."""
    hue = hue % 1.0
    sector = int(hue * 6.0)
    frac = hue * 6.0 - sector
    p = val * (1.0 - sat)
    q = val * (1.0 - frac * sat)
    t = val * (1.0 - (1.0 - frac) * sat)
    table = (
        (val, t, p),
        (q, val, p),
        (p, val, t),
        (p, q, val),
        (t, p, val),
        (val, p, q),
    )
    r, g, b = table[sector % 6]
    return Color(int(r * 255), int(g * 255), int(b * 255))


def _accelerations(a1: float, o1: float, a2: float, o2: float) -> tuple[float, float]:
    """Angular accelerations from the double-pendulum equations of motion."""
    delta = a2 - a1
    cos_d = math.cos(delta)
    sin_d = math.sin(delta)
    den1 = (M1 + M2) * L1 - M2 * L1 * cos_d * cos_d
    domega1 = (
        M2 * L1 * o1 * o1 * sin_d * cos_d
        + M2 * GRAVITY * math.sin(a2) * cos_d
        + M2 * L2 * o2 * o2 * sin_d
        - (M1 + M2) * GRAVITY * math.sin(a1)
    ) / den1
    den2 = (L2 / L1) * den1
    domega2 = (
        -M2 * L2 * o2 * o2 * sin_d * cos_d
        + (M1 + M2) * GRAVITY * math.sin(a1) * cos_d
        - (M1 + M2) * L1 * o1 * o1 * sin_d
        - (M1 + M2) * GRAVITY * math.sin(a2)
    ) / den2
    return domega1, domega2


def _derivative(state: State) -> State:
    a1, o1, a2, o2 = state
    domega1, domega2 = _accelerations(a1, o1, a2, o2)
    return (o1, domega1, o2, domega2)


def _advance(state: State, slope: State, step: float) -> State:
    return (
        state[0] + slope[0] * step,
        state[1] + slope[1] * step,
        state[2] + slope[2] * step,
        state[3] + slope[3] * step,
    )


def rk4_step(state: State, dt: float) -> State:
    """One classical 4th-order Runge-Kutta step of the pendulum state."""
    k1 = _derivative(state)
    k2 = _derivative(_advance(state, k1, dt * 0.5))
    k3 = _derivative(_advance(state, k2, dt * 0.5))
    k4 = _derivative(_advance(state, k3, dt))
    return (
        state[0] + dt / 6.0 * (k1[0] + 2.0 * k2[0] + 2.0 * k3[0] + k4[0]),
        state[1] + dt / 6.0 * (k1[1] + 2.0 * k2[1] + 2.0 * k3[1] + k4[1]),
        state[2] + dt / 6.0 * (k1[2] + 2.0 * k2[2] + 2.0 * k3[2] + k4[2]),
        state[3] + dt / 6.0 * (k1[3] + 2.0 * k2[3] + 2.0 * k3[3] + k4[3]),
    )


def _bob_positions(
    state: State, pivot: tuple[float, float]
) -> tuple[tuple[int, int], tuple[int, int]]:
    a1, _o1, a2, _o2 = state
    px, py = pivot
    x1 = px + L1 * math.sin(a1)
    y1 = py + L1 * math.cos(a1)
    x2 = x1 + L2 * math.sin(a2)
    y2 = y1 + L2 * math.cos(a2)
    return (round(x1), round(y1)), (round(x2), round(y2))


def _draw_frame(
    canvas: Canvas,
    pivot: tuple[float, float],
    state: State,
    trail: list[tuple[int, int]],
    hue: float,
) -> None:
    canvas.clear()
    bob1, bob2 = _bob_positions(state, pivot)
    # Rainbow ribbon: newest segments brightest, hue drifting along the tail.
    count = len(trail)
    prev: tuple[int, int] | None = None
    for i, point in enumerate(trail):
        if prev is not None:
            age = i / count
            color = _hsv(hue - 0.4 * (1.0 - age)).scaled(0.1 + 0.9 * age)
            canvas.draw_line(prev[0], prev[1], point[0], point[1], color)
        prev = point
    # Rods and bobs over the top.
    pivot_px = (round(pivot[0]), round(pivot[1]))
    canvas.draw_line(pivot_px[0], pivot_px[1], bob1[0], bob1[1], Color(150, 160, 180))
    canvas.draw_line(bob1[0], bob1[1], bob2[0], bob2[1], Color(210, 220, 240))
    canvas.draw_circle(bob1[0], bob1[1], 2, Color(120, 200, 255), fill=True)
    canvas.draw_circle(bob2[0], bob2[1], 3, _hsv(hue), fill=True)


def wants_animation() -> bool:
    """Animate by default in a real terminal; ``--animate``/``--static`` override."""
    if "--animate" in sys.argv:
        return True
    if "--static" in sys.argv:
        return False
    return sys.stdout.isatty()


def main() -> None:
    backend = BrailleBackend()
    canvas = Canvas(COLS, ROWS, backend)
    pivot = (canvas.pixel_width / 2.0, canvas.pixel_height * 0.32)
    state: State = (THETA1, 0.0, THETA2, 0.0)
    trail: list[tuple[int, int]] = []

    if not wants_animation():
        hue = 0.0
        for _ in range(STATIC_FRAMES):
            for _sub in range(SUBSTEPS):
                state = rk4_step(state, DT)
            _, bob2 = _bob_positions(state, pivot)
            trail.append(bob2)
            if len(trail) > TRAIL_LEN:
                del trail[0]
            hue += 0.0015
        _draw_frame(canvas, pivot, state, trail, hue)
        print(canvas.compose().to_text())
        print(f"\n{COLS}x{ROWS} cells via braille — RK4 double pendulum ♾️")
        return

    renderer = TerminalRenderer(COLS, ROWS, sys.stdout)
    renderer.start()
    hue = 0.0
    frames = int(DURATION * FPS)
    try:
        for _ in range(frames):
            frame_start = time.perf_counter()
            for _sub in range(SUBSTEPS):
                state = rk4_step(state, DT)
            _, bob2 = _bob_positions(state, pivot)
            trail.append(bob2)
            if len(trail) > TRAIL_LEN:
                del trail[0]
            hue += 0.006
            _draw_frame(canvas, pivot, state, trail, hue)
            renderer.present(canvas.compose())
            spare = 1.0 / FPS - (time.perf_counter() - frame_start)
            if spare > 0.0:
                time.sleep(spare)
    except KeyboardInterrupt:
        pass
    finally:
        renderer.stop()


if __name__ == "__main__":
    main()
