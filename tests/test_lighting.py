"""Tests for the lighting subsystem."""

from __future__ import annotations

import pytest

from termsim.lighting import Light, LightField
from termsim.math import AABB, Vector2
from termsim.renderer import Color


def test_light_contribution_falloff() -> None:
    light = Light(Vector2(0.0, 0.0), radius=10.0, intensity=1.0)
    assert light.contribution(Vector2(0.0, 0.0)) == pytest.approx(1.0)
    assert light.contribution(Vector2(5.0, 0.0)) == pytest.approx(0.5)
    assert light.contribution(Vector2(10.0, 0.0)) == 0.0
    assert light.contribution(Vector2(20.0, 0.0)) == 0.0


def test_field_ambient_and_accumulation() -> None:
    field = LightField(ambient=0.1)
    assert field.sample(Vector2(0.0, 0.0)) == pytest.approx(0.1)
    field.add_light(Light(Vector2(0.0, 0.0), radius=10.0, intensity=0.5))
    assert field.sample(Vector2(0.0, 0.0)) == pytest.approx(0.6)


def test_field_clamps_to_one() -> None:
    field = LightField(ambient=0.5)
    field.add_light(Light(Vector2(0.0, 0.0), radius=10.0, intensity=5.0))
    assert field.sample(Vector2(0.0, 0.0)) == 1.0


def test_shade_dims_color() -> None:
    field = LightField(ambient=0.5)
    shaded = field.shade(Color(200, 100, 50), Vector2(0.0, 0.0))
    assert shaded == Color(100, 50, 25)


def test_occluder_casts_shadow() -> None:
    field = LightField(ambient=0.1)
    field.add_light(Light(Vector2(10.0, 0.0), radius=100.0, intensity=1.0))
    point = Vector2(0.0, 0.0)
    lit = field.sample(point)
    field.add_occluder(AABB(Vector2(4.0, -1.0), Vector2(6.0, 1.0)))
    shadowed = field.sample(point)
    assert lit > 0.5
    assert shadowed == pytest.approx(0.1)  # only ambient remains
