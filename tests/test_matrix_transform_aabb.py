"""Tests for Matrix3, Transform, and AABB."""

from __future__ import annotations

import math

import pytest

from termsim.math import AABB, Matrix3, Transform, Vector2


def test_identity_is_a_noop() -> None:
    p = Vector2(3.0, 7.0)
    assert Matrix3.identity().transform_point(p).is_close(p)


def test_translation_affects_points_not_vectors() -> None:
    m = Matrix3.translation(2.0, 3.0)
    assert m.transform_point(Vector2(1.0, 1.0)).is_close(Vector2(3.0, 4.0))
    # Direction vectors ignore translation.
    assert m.transform_vector(Vector2(1.0, 1.0)).is_close(Vector2(1.0, 1.0))


def test_scaling_and_rotation() -> None:
    assert (
        Matrix3.scaling(2.0, 3.0)
        .transform_point(Vector2(1.0, 1.0))
        .is_close(Vector2(2.0, 3.0))
    )
    rotated = Matrix3.rotation(math.pi / 2.0).transform_point(Vector2(1.0, 0.0))
    assert rotated.is_close(Vector2(0.0, 1.0), tol=1e-9)


def test_from_trs() -> None:
    m = Matrix3.from_trs(Vector2(5.0, 5.0), 0.0, Vector2(2.0, 2.0))
    assert m.transform_point(Vector2(1.0, 1.0)).is_close(Vector2(7.0, 7.0))


def test_multiply_is_apply_other_then_self() -> None:
    a = Matrix3.translation(10.0, 0.0)
    b = Matrix3.scaling(2.0, 2.0)
    p = Vector2(1.0, 1.0)
    composed = a @ b
    assert composed.transform_point(p).is_close(a.transform_point(b.transform_point(p)))


def test_inverse_round_trips() -> None:
    m = Matrix3.from_trs(Vector2(3.0, -4.0), 0.9, Vector2(2.0, 0.5))
    identity = m @ m.inverse()
    assert identity.is_close(Matrix3.identity(), tol=1e-9)


def test_inverse_of_singular_raises() -> None:
    singular = Matrix3.scaling(0.0, 0.0)
    with pytest.raises(ValueError):
        singular.inverse()


def test_transform_round_trip() -> None:
    tf = Transform(position=Vector2(4.0, 2.0), rotation=0.7, scale=Vector2(1.5, 2.0))
    local = Vector2(1.0, 1.0)
    world = tf.transform_point(local)
    assert tf.inverse_transform_point(world).is_close(local, tol=1e-9)


def test_transform_copy_is_independent() -> None:
    tf = Transform(position=Vector2(1.0, 1.0))
    clone = tf.copy()
    clone.position.x = 99.0
    assert tf.position.x == 1.0


def test_aabb_from_center_size() -> None:
    box = AABB.from_center_size(Vector2(0.0, 0.0), Vector2(2.0, 4.0))
    assert box.min.is_close(Vector2(-1.0, -2.0))
    assert box.max.is_close(Vector2(1.0, 2.0))
    assert box.center().is_close(Vector2(0.0, 0.0))
    assert math.isclose(box.width, 2.0)
    assert math.isclose(box.height, 4.0)
    assert math.isclose(box.area(), 8.0)


def test_aabb_contains_and_intersects() -> None:
    a = AABB(Vector2(0.0, 0.0), Vector2(2.0, 2.0))
    b = AABB(Vector2(1.0, 1.0), Vector2(3.0, 3.0))
    far = AABB(Vector2(5.0, 5.0), Vector2(6.0, 6.0))
    assert a.contains_point(Vector2(1.0, 1.0))
    assert not a.contains_point(Vector2(3.0, 3.0))
    assert a.intersects(b)
    assert not a.intersects(far)


def test_aabb_merge_expand_translate() -> None:
    a = AABB(Vector2(0.0, 0.0), Vector2(1.0, 1.0))
    b = AABB(Vector2(2.0, 2.0), Vector2(3.0, 3.0))
    merged = a.merged(b)
    assert merged.min.is_close(Vector2(0.0, 0.0))
    assert merged.max.is_close(Vector2(3.0, 3.0))
    assert a.expanded(1.0).min.is_close(Vector2(-1.0, -1.0))
    assert a.translated(Vector2(5.0, 0.0)).min.is_close(Vector2(5.0, 0.0))


def test_aabb_from_points() -> None:
    box = AABB.from_points([Vector2(1.0, 5.0), Vector2(-2.0, 3.0), Vector2(4.0, -1.0)])
    assert box.min.is_close(Vector2(-2.0, -1.0))
    assert box.max.is_close(Vector2(4.0, 5.0))


def test_aabb_from_points_empty_raises() -> None:
    with pytest.raises(ValueError):
        AABB.from_points([])
