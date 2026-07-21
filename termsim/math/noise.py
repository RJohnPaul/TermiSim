"""Coherent gradient noise (2D Perlin) and fractal Brownian motion.

Smooth, repeatable noise for terrain heightfields, cloud/fog density, organic
particle motion, and camera shake. The generator is seeded and deterministic; a
module-level default field (seed 0) backs the convenience functions
:func:`perlin` and :func:`fbm`. That default holds an immutable permutation table
(a constant, not mutable global state), so the free functions are pure.
"""

from __future__ import annotations

import math

from .rng import Rng

#: Eight unit-ish gradient directions hashed into by the permutation table.
_GRAD2: tuple[tuple[float, float], ...] = (
    (1.0, 0.0),
    (-1.0, 0.0),
    (0.0, 1.0),
    (0.0, -1.0),
    (0.7071067811865476, 0.7071067811865476),
    (-0.7071067811865476, 0.7071067811865476),
    (0.7071067811865476, -0.7071067811865476),
    (-0.7071067811865476, -0.7071067811865476),
)


def _fade(t: float) -> float:
    """Perlin's quintic ease curve (zero 1st/2nd derivatives at 0 and 1)."""
    return t * t * t * (t * (t * 6.0 - 15.0) + 10.0)


class PerlinNoise:
    """A 2D Perlin noise field with a seed-derived permutation table."""

    __slots__ = ("_perm",)

    def __init__(self, seed: int = 0) -> None:
        rng = Rng(seed)
        table = list(range(256))
        # Fisher-Yates shuffle driven by the deterministic generator.
        for i in range(255, 0, -1):
            j = rng.randint(0, i)
            table[i], table[j] = table[j], table[i]
        # Duplicate so index lookups never need a modulo.
        self._perm: tuple[int, ...] = tuple(table + table)

    def _grad(self, hash_value: int, x: float, y: float) -> float:
        gx, gy = _GRAD2[hash_value & 7]
        return gx * x + gy * y

    def at(self, x: float, y: float) -> float:
        """Sample the field at ``(x, y)``; output is approximately ``[-1, 1]``."""
        perm = self._perm
        xi = math.floor(x) & 255
        yi = math.floor(y) & 255
        xf = x - math.floor(x)
        yf = y - math.floor(y)
        u = _fade(xf)
        v = _fade(yf)

        aa = perm[perm[xi] + yi]
        ab = perm[perm[xi] + yi + 1]
        ba = perm[perm[xi + 1] + yi]
        bb = perm[perm[xi + 1] + yi + 1]

        x1 = _lerp(self._grad(aa, xf, yf), self._grad(ba, xf - 1.0, yf), u)
        x2 = _lerp(
            self._grad(ab, xf, yf - 1.0),
            self._grad(bb, xf - 1.0, yf - 1.0),
            u,
        )
        return _lerp(x1, x2, v)

    def fbm(
        self,
        x: float,
        y: float,
        octaves: int = 4,
        lacunarity: float = 2.0,
        gain: float = 0.5,
    ) -> float:
        """Fractal Brownian motion: summed octaves of noise, normalized to ~[-1, 1]."""
        amplitude = 1.0
        frequency = 1.0
        total = 0.0
        norm = 0.0
        for _ in range(max(1, octaves)):
            total += amplitude * self.at(x * frequency, y * frequency)
            norm += amplitude
            amplitude *= gain
            frequency *= lacunarity
        return total / norm if norm > 0.0 else 0.0


def _lerp(a: float, b: float, t: float) -> float:
    return a + t * (b - a)


# Default immutable field backing the module-level convenience functions.
_DEFAULT_FIELD = PerlinNoise(seed=0)


def perlin(x: float, y: float) -> float:
    """Sample the default Perlin field at ``(x, y)``."""
    return _DEFAULT_FIELD.at(x, y)


def fbm(
    x: float,
    y: float,
    octaves: int = 4,
    lacunarity: float = 2.0,
    gain: float = 0.5,
) -> float:
    """Fractal Brownian motion from the default field (see :meth:`PerlinNoise.fbm`)."""
    return _DEFAULT_FIELD.fbm(x, y, octaves, lacunarity, gain)


__all__ = ["PerlinNoise", "fbm", "perlin"]
