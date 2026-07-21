"""Microbenchmarks for the math foundation.

Not a correctness suite (that is ``tests/``); this tracks the cost of the hot
primitives so regressions are visible. Run::

    python benchmarks/bench_math.py

It deliberately compares the functional style (allocates a new vector) against
the in-place style (no allocation) to make the trade-off measurable.
"""

from __future__ import annotations

import timeit

from termsim.math import PerlinNoise, Rng, Vector2


def _report(label: str, seconds: float, iterations: int) -> None:
    ns_each = seconds / iterations * 1e9
    print(f"{label:<34} {ns_each:8.1f} ns/op   ({iterations:,} ops)")


def bench_vector_functional(iterations: int = 1_000_000) -> None:
    a = Vector2(1.0, 2.0)
    b = Vector2(3.0, 4.0)
    elapsed = timeit.timeit(lambda: a + b * 0.5, number=iterations)
    _report("Vector2 a + b*0.5 (allocates)", elapsed, iterations)


def bench_vector_in_place(iterations: int = 1_000_000) -> None:
    a = Vector2(1.0, 2.0)
    b = Vector2(3.0, 4.0)
    elapsed = timeit.timeit(lambda: a.add_scaled_(b, 0.5), number=iterations)
    _report("Vector2 add_scaled_ (in place)", elapsed, iterations)


def bench_rng(iterations: int = 1_000_000) -> None:
    rng = Rng(1)
    elapsed = timeit.timeit(rng.random, number=iterations)
    _report("Rng.random()", elapsed, iterations)


def bench_perlin(iterations: int = 200_000) -> None:
    field = PerlinNoise(seed=0)
    state = {"t": 0.0}

    def sample() -> float:
        state["t"] += 0.01
        return field.at(state["t"], state["t"] * 0.5)

    elapsed = timeit.timeit(sample, number=iterations)
    _report("PerlinNoise.at(x, y)", elapsed, iterations)


def main() -> None:
    print("TermSim math microbenchmarks\n" + "-" * 56)
    bench_vector_functional()
    bench_vector_in_place()
    bench_rng()
    bench_perlin()


if __name__ == "__main__":
    main()
