"""Tests for interpolation helpers, Bezier curves, and springs."""

from __future__ import annotations

import math

from termsim.math import (
    CubicBezier,
    QuadraticBezier,
    Spring,
    Vector2,
    Vector2Spring,
    clamp,
    clamp01,
    critical_damping,
    inverse_lerp,
    lerp,
    lerp_angle,
    move_toward,
    ping_pong,
    remap,
    sign,
    smootherstep,
    smoothstep,
    wrap,
    wrap_angle,
)


def test_clamp_and_lerp() -> None:
    assert clamp(5.0, 0.0, 3.0) == 3.0
    assert clamp(-1.0, 0.0, 3.0) == 0.0
    assert clamp01(2.0) == 1.0
    assert lerp(0.0, 10.0, 0.25) == 2.5
    assert math.isclose(inverse_lerp(0.0, 10.0, 2.5), 0.25)
    assert math.isclose(remap(5.0, 0.0, 10.0, 0.0, 100.0), 50.0)


def test_inverse_lerp_degenerate() -> None:
    assert inverse_lerp(4.0, 4.0, 4.0) == 0.0


def test_smoothstep_endpoints_and_mid() -> None:
    assert smoothstep(0.0, 1.0, -1.0) == 0.0
    assert smoothstep(0.0, 1.0, 2.0) == 1.0
    assert math.isclose(smoothstep(0.0, 1.0, 0.5), 0.5)
    assert math.isclose(smootherstep(0.0, 1.0, 0.5), 0.5)


def test_move_toward_and_sign() -> None:
    assert move_toward(0.0, 10.0, 3.0) == 3.0
    assert move_toward(0.0, 2.0, 3.0) == 2.0
    assert move_toward(5.0, 0.0, 3.0) == 2.0
    assert sign(-4.0) == -1.0
    assert sign(0.0) == 0.0
    assert sign(2.0) == 1.0


def test_wrap_and_ping_pong() -> None:
    assert math.isclose(wrap(5.0, 0.0, 3.0), 2.0)
    assert math.isclose(wrap(-1.0, 0.0, 3.0), 2.0)
    assert math.isclose(ping_pong(4.0, 3.0), 2.0)
    assert math.isclose(ping_pong(1.0, 3.0), 1.0)


def test_angle_helpers() -> None:
    assert math.isclose(wrap_angle(3.0 * math.pi), math.pi)
    # shortest arc from just below +pi to just above -pi is short and positive
    result = lerp_angle(3.0, -3.0, 0.5)
    assert -math.pi <= result <= math.pi


def test_cubic_bezier_endpoints_and_mid() -> None:
    curve = CubicBezier(
        Vector2(0.0, 0.0),
        Vector2(1.0, 0.0),
        Vector2(2.0, 0.0),
        Vector2(3.0, 0.0),
    )
    assert curve.at(0.0).is_close(Vector2(0.0, 0.0))
    assert curve.at(1.0).is_close(Vector2(3.0, 0.0))
    assert curve.at(0.5).is_close(Vector2(1.5, 0.0))
    assert math.isclose(curve.length(), 3.0, rel_tol=1e-3)


def test_cubic_bezier_tangent_at_start() -> None:
    curve = CubicBezier(
        Vector2(0.0, 0.0),
        Vector2(1.0, 0.0),
        Vector2(2.0, 0.0),
        Vector2(3.0, 0.0),
    )
    assert curve.tangent(0.0).is_close(Vector2(3.0, 0.0))


def test_quadratic_bezier() -> None:
    curve = QuadraticBezier(Vector2(0.0, 0.0), Vector2(1.0, 1.0), Vector2(2.0, 0.0))
    assert curve.at(0.0).is_close(Vector2(0.0, 0.0))
    assert curve.at(1.0).is_close(Vector2(2.0, 0.0))
    assert curve.at(0.5).is_close(Vector2(1.0, 0.5))


def test_spring_settles_to_target() -> None:
    spring = Spring(target=10.0)
    for _ in range(4000):
        spring.update(1.0 / 240.0)
    assert math.isclose(spring.value, 10.0, abs_tol=1e-3)
    assert spring.at_rest(tol=1e-2)


def test_spring_snap_to() -> None:
    spring = Spring(value=5.0, velocity=3.0)
    spring.snap_to(1.0)
    assert spring.value == 1.0
    assert spring.velocity == 0.0


def test_spring_zero_dt_is_noop() -> None:
    spring = Spring(value=2.0, target=10.0)
    assert spring.update(0.0) == 2.0


def test_vector2_spring_settles() -> None:
    spring = Vector2Spring(target=Vector2(3.0, -4.0))
    for _ in range(4000):
        spring.update(1.0 / 240.0)
    assert spring.value.is_close(Vector2(3.0, -4.0), tol=1e-2)


def test_critical_damping_formula() -> None:
    assert math.isclose(critical_damping(100.0, 1.0), 20.0)
