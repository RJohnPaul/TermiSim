"""Tests for Vector2 and Vector3."""

from __future__ import annotations

import math

from termsim.math import Vector2, Vector3


def test_vector2_construction_and_constants() -> None:
    assert Vector2().as_tuple() == (0.0, 0.0)
    assert Vector2.zero().as_tuple() == (0.0, 0.0)
    assert Vector2.one().as_tuple() == (1.0, 1.0)
    assert Vector2.from_tuple((3, 4)).as_tuple() == (3.0, 4.0)


def test_vector2_from_angle() -> None:
    v = Vector2.from_angle(0.0)
    assert v.is_close(Vector2(1.0, 0.0))
    assert math.isclose(Vector2.from_angle(0.5, 2.0).length(), 2.0)


def test_vector2_arithmetic_returns_new() -> None:
    a = Vector2(1.0, 2.0)
    b = Vector2(3.0, 4.0)
    assert (a + b).as_tuple() == (4.0, 6.0)
    assert (b - a).as_tuple() == (2.0, 2.0)
    assert (a * 2.0).as_tuple() == (2.0, 4.0)
    assert (2.0 * a).as_tuple() == (2.0, 4.0)
    assert (b / 2.0).as_tuple() == (1.5, 2.0)
    assert (-a).as_tuple() == (-1.0, -2.0)
    # operands are unchanged
    assert a.as_tuple() == (1.0, 2.0)


def test_vector2_in_place_ops_mutate() -> None:
    a = Vector2(1.0, 1.0)
    a += Vector2(2.0, 3.0)
    assert a.as_tuple() == (3.0, 4.0)
    a.add_scaled_(Vector2(1.0, 0.0), 5.0)
    assert a.as_tuple() == (8.0, 4.0)
    a.scale_(0.5)
    assert a.as_tuple() == (4.0, 2.0)


def test_vector2_is_unhashable() -> None:
    try:
        hash(Vector2(1.0, 2.0))
    except TypeError:
        return
    raise AssertionError("Vector2 must be unhashable")


def test_vector2_geometry() -> None:
    assert math.isclose(Vector2(3.0, 4.0).length(), 5.0)
    assert math.isclose(Vector2(3.0, 4.0).length_squared(), 25.0)
    assert math.isclose(Vector2(1.0, 0.0).dot(Vector2(0.0, 1.0)), 0.0)
    assert math.isclose(Vector2(1.0, 0.0).cross(Vector2(0.0, 1.0)), 1.0)
    assert Vector2(2.0, 0.0).normalized().is_close(Vector2(1.0, 0.0))
    assert Vector2(0.0, 0.0).normalized().is_zero()


def test_vector2_rotation_and_perpendicular() -> None:
    rotated = Vector2(1.0, 0.0).rotated(math.pi / 2.0)
    assert rotated.is_close(Vector2(0.0, 1.0), tol=1e-9)
    assert Vector2(1.0, 0.0).perpendicular().is_close(Vector2(0.0, 1.0))
    assert math.isclose(Vector2(0.0, 1.0).angle(), math.pi / 2.0)


def test_vector2_reflect_project_reject() -> None:
    reflected = Vector2(1.0, -1.0).reflect(Vector2(0.0, 1.0))
    assert reflected.is_close(Vector2(1.0, 1.0))
    projected = Vector2(2.0, 3.0).project(Vector2(1.0, 0.0))
    assert projected.is_close(Vector2(2.0, 0.0))
    rejected = Vector2(2.0, 3.0).reject(Vector2(1.0, 0.0))
    assert rejected.is_close(Vector2(0.0, 3.0))


def test_vector2_clamped_length_and_lerp() -> None:
    assert Vector2(3.0, 4.0).clamped_length(5.0).is_close(Vector2(3.0, 4.0))
    assert Vector2(3.0, 4.0).clamped_length(2.5).is_close(Vector2(1.5, 2.0))
    assert Vector2(0.0, 0.0).lerp(Vector2(10.0, 0.0), 0.5).is_close(Vector2(5.0, 0.0))


def test_vector2_angle_to() -> None:
    angle = Vector2(1.0, 0.0).angle_to(Vector2(0.0, 1.0))
    assert math.isclose(angle, math.pi / 2.0)


def test_vector3_basic() -> None:
    a = Vector3(1.0, 2.0, 3.0)
    b = Vector3(4.0, 5.0, 6.0)
    assert (a + b).as_tuple() == (5.0, 7.0, 9.0)
    assert math.isclose(a.dot(b), 32.0)
    assert math.isclose(Vector3(0.0, 0.0, 3.0).length(), 3.0)


def test_vector3_cross() -> None:
    x = Vector3(1.0, 0.0, 0.0)
    y = Vector3(0.0, 1.0, 0.0)
    assert x.cross(y).is_close(Vector3(0.0, 0.0, 1.0))


def test_vector3_normalized_and_lerp() -> None:
    assert Vector3(0.0, 0.0, 5.0).normalized().is_close(Vector3(0.0, 0.0, 1.0))
    assert Vector3.zero().normalized().is_close(Vector3.zero())
    mid = Vector3(0.0, 0.0, 0.0).lerp(Vector3(2.0, 4.0, 6.0), 0.5)
    assert mid.is_close(Vector3(1.0, 2.0, 3.0))
