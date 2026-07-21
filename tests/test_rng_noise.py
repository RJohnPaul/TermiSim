"""Tests for the deterministic RNG and Perlin/fBm noise."""

from __future__ import annotations

import math

import pytest

from termsim.math import PerlinNoise, Rng, fbm, perlin


def test_rng_is_deterministic() -> None:
    a = Rng(42)
    b = Rng(42)
    assert [a.next_u64() for _ in range(8)] == [b.next_u64() for _ in range(8)]


def test_rng_random_in_unit_interval() -> None:
    rng = Rng(1)
    for _ in range(1000):
        value = rng.random()
        assert 0.0 <= value < 1.0


def test_rng_uniform_and_randint_bounds() -> None:
    rng = Rng(7)
    for _ in range(1000):
        assert 5.0 <= rng.uniform(5.0, 9.0) < 9.0
        assert 1 <= rng.randint(1, 6) <= 6


def test_rng_randint_invalid_range() -> None:
    with pytest.raises(ValueError):
        Rng(0).randint(5, 1)


def test_rng_chance_extremes() -> None:
    rng = Rng(3)
    assert all(not rng.chance(0.0) for _ in range(100))
    assert all(rng.chance(1.0) for _ in range(100))


def test_rng_pick_empty_raises() -> None:
    with pytest.raises(IndexError):
        Rng(0).pick([])


def test_rng_unit_vector_and_circle() -> None:
    rng = Rng(99)
    for _ in range(200):
        assert math.isclose(rng.unit_vector2().length(), 1.0, abs_tol=1e-9)
        assert rng.in_unit_circle().length() <= 1.0 + 1e-9


def test_rng_state_snapshot_restore() -> None:
    rng = Rng(123)
    rng.next_u64()
    saved = rng.state
    expected = [rng.next_u64() for _ in range(5)]
    rng.state = saved
    assert [rng.next_u64() for _ in range(5)] == expected


def test_rng_fork_is_independent() -> None:
    parent = Rng(2024)
    child = parent.fork()
    # The child has its own stream; parent continues separately.
    child_seq = [child.next_u64() for _ in range(5)]
    parent_seq = [parent.next_u64() for _ in range(5)]
    assert child_seq != parent_seq


def test_perlin_is_deterministic() -> None:
    a = PerlinNoise(seed=5)
    b = PerlinNoise(seed=5)
    assert a.at(1.3, 2.7) == b.at(1.3, 2.7)


def test_perlin_zero_at_integer_lattice() -> None:
    for x in range(-3, 4):
        for y in range(-3, 4):
            assert abs(perlin(float(x), float(y))) < 1e-9


def test_perlin_within_expected_range() -> None:
    field = PerlinNoise(seed=11)
    for i in range(50):
        for j in range(50):
            value = field.at(i * 0.137, j * 0.137)
            assert -1.2 <= value <= 1.2


def test_fbm_deterministic_and_bounded() -> None:
    first = fbm(0.3, 0.7, octaves=4)
    second = fbm(0.3, 0.7, octaves=4)
    assert first == second
    assert -1.2 <= first <= 1.2
