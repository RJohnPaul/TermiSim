"""Tests for the cellular fluid/powder simulation."""

from __future__ import annotations

from termsim.fluids import CellGrid, Material
from termsim.math import Rng


def _snapshot(grid: CellGrid) -> list[int]:
    return [int(grid.get(x, y)) for y in range(grid.height) for x in range(grid.width)]


def test_sand_falls_to_bottom() -> None:
    grid = CellGrid(3, 5)
    grid.set(1, 0, Material.SAND)
    rng = Rng(0)
    for _ in range(10):
        grid.step(rng)
    assert grid.get(1, 4) == Material.SAND
    assert grid.count(Material.SAND) == 1


def test_sand_is_conserved() -> None:
    grid = CellGrid(8, 8)
    grid.fill_rect(2, 0, 4, 2, Material.SAND)
    before = grid.count(Material.SAND)
    rng = Rng(1)
    for _ in range(50):
        grid.step(rng)
    assert grid.count(Material.SAND) == before


def test_wall_blocks_sand_in_column() -> None:
    grid = CellGrid(1, 5)
    grid.set(0, 3, Material.WALL)
    grid.set(0, 0, Material.SAND)
    rng = Rng(2)
    for _ in range(10):
        grid.step(rng)
    assert grid.get(0, 2) == Material.SAND  # rests on top of the wall
    assert grid.get(0, 3) == Material.WALL


def test_water_reaches_bottom_and_is_conserved() -> None:
    grid = CellGrid(5, 5)
    grid.set(2, 0, Material.WATER)
    grid.set(2, 1, Material.WATER)
    grid.set(2, 2, Material.WATER)
    rng = Rng(3)
    for _ in range(40):
        grid.step(rng)
    assert grid.count(Material.WATER) == 3
    bottom_water = sum(1 for x in range(grid.width) if grid.get(x, 4) == Material.WATER)
    assert bottom_water >= 1


def test_sand_sinks_through_water() -> None:
    grid = CellGrid(1, 5)
    for y in range(1, 5):
        grid.set(0, y, Material.WATER)
    grid.set(0, 0, Material.SAND)
    rng = Rng(4)
    for _ in range(20):
        grid.step(rng)
    assert grid.get(0, 4) == Material.SAND
    assert grid.get(0, 0) == Material.WATER


def test_simulation_is_deterministic() -> None:
    def run() -> list[int]:
        grid = CellGrid(10, 10)
        grid.fill_rect(3, 0, 4, 3, Material.SAND)
        grid.fill_rect(0, 5, 10, 1, Material.WATER)
        rng = Rng(99)
        for _ in range(60):
            grid.step(rng)
        return _snapshot(grid)

    assert run() == run()


def test_smoke_rises() -> None:
    grid = CellGrid(1, 5)
    grid.set(0, 4, Material.SMOKE)
    rng = Rng(5)
    # Step a few times; smoke should move upward off the bottom row.
    for _ in range(3):
        grid.step(rng)
    assert grid.get(0, 4) != Material.SMOKE
