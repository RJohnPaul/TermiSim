"""Narrow-phase collision detection.

Produces a :class:`Contact` (normal + penetration) for overlapping collider
pairs. Supported shape pairs: circle/circle, circle/box, and box/box (all boxes
are axis-aligned). Every contact normal is normalized to point from ``a`` to
``b`` so the solver can apply impulses consistently.
"""

from __future__ import annotations

import math

from termsim.ecs import Entity
from termsim.math import EPSILON, Transform, Vector2, clamp

from .collider import BoxCollider, CircleCollider, ColliderBase
from .contact import Contact


def _circle_circle(
    a: Entity,
    ca: CircleCollider,
    ta: Transform,
    b: Entity,
    cb: CircleCollider,
    tb: Transform,
) -> Contact | None:
    pa = ca.center(ta)
    pb = cb.center(tb)
    delta = pb - pa
    radius_sum = ca.radius + cb.radius
    dist_sq = delta.length_squared()
    if dist_sq >= radius_sum * radius_sum:
        return None
    dist = math.sqrt(dist_sq)
    normal = delta * (1.0 / dist) if dist > EPSILON else Vector2(0.0, -1.0)
    return Contact(a, b, normal, radius_sum - dist)


def _circle_box_normal(
    circle: CircleCollider,
    ct: Transform,
    box: BoxCollider,
    bt: Transform,
) -> tuple[Vector2, float] | None:
    """Return (normal from circle toward box, penetration) or ``None``."""
    center = circle.center(ct)
    box_center = box.center(bt)
    half = box.half_extents
    closest = Vector2(
        clamp(center.x, box_center.x - half.x, box_center.x + half.x),
        clamp(center.y, box_center.y - half.y, box_center.y + half.y),
    )
    delta = center - closest
    dist_sq = delta.length_squared()
    if dist_sq < EPSILON:
        # Circle center is inside the box: eject along the shallowest axis.
        overlap_x = half.x - abs(center.x - box_center.x)
        overlap_y = half.y - abs(center.y - box_center.y)
        if overlap_x < overlap_y:
            sign = 1.0 if center.x < box_center.x else -1.0
            return Vector2(sign, 0.0), overlap_x + circle.radius
        sign = 1.0 if center.y < box_center.y else -1.0
        return Vector2(0.0, sign), overlap_y + circle.radius
    if dist_sq > circle.radius * circle.radius:
        return None
    dist = math.sqrt(dist_sq)
    # ``closest - center`` points from the circle toward the box surface.
    normal = (closest - center) * (1.0 / dist)
    return normal, circle.radius - dist


def _box_box(
    a: Entity,
    ba: BoxCollider,
    ta: Transform,
    b: Entity,
    bb: BoxCollider,
    tb: Transform,
) -> Contact | None:
    ca = ba.center(ta)
    cb = bb.center(tb)
    dx = cb.x - ca.x
    overlap_x = (ba.half_extents.x + bb.half_extents.x) - abs(dx)
    if overlap_x <= 0.0:
        return None
    dy = cb.y - ca.y
    overlap_y = (ba.half_extents.y + bb.half_extents.y) - abs(dy)
    if overlap_y <= 0.0:
        return None
    if overlap_x < overlap_y:
        normal = Vector2(1.0 if dx > 0.0 else -1.0, 0.0)
        return Contact(a, b, normal, overlap_x)
    normal = Vector2(0.0, 1.0 if dy > 0.0 else -1.0)
    return Contact(a, b, normal, overlap_y)


def detect(
    a: Entity,
    col_a: ColliderBase,
    ta: Transform,
    b: Entity,
    col_b: ColliderBase,
    tb: Transform,
) -> Contact | None:
    """Detect a contact between two colliders, normal pointing from ``a`` to ``b``."""
    contact: Contact | None
    if isinstance(col_a, CircleCollider) and isinstance(col_b, CircleCollider):
        contact = _circle_circle(a, col_a, ta, b, col_b, tb)
    elif isinstance(col_a, CircleCollider) and isinstance(col_b, BoxCollider):
        result = _circle_box_normal(col_a, ta, col_b, tb)
        contact = None if result is None else Contact(a, b, result[0], result[1])
    elif isinstance(col_a, BoxCollider) and isinstance(col_b, CircleCollider):
        result = _circle_box_normal(col_b, tb, col_a, ta)
        # result normal points from circle (b) toward box (a); flip for a -> b.
        contact = None if result is None else Contact(a, b, -result[0], result[1])
    elif isinstance(col_a, BoxCollider) and isinstance(col_b, BoxCollider):
        contact = _box_box(a, col_a, ta, b, col_b, tb)
    else:
        contact = None
    if contact is not None and (col_a.is_sensor or col_b.is_sensor):
        contact.sensor = True
    return contact


__all__ = ["detect"]
