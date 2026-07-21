"""Cellular fluid and powder simulation (Layer 3).

A grid-based cellular automaton ("falling sand") for granular and liquid
materials — distinct from the particle subsystem. Sand piles, water levels out,
smoke rises and dissipates, walls block. Deterministic given a seeded RNG.
"""

from __future__ import annotations

from .cell_grid import CellGrid, Material
from .render import PALETTE, render_cell_grid

__all__ = ["PALETTE", "CellGrid", "Material", "render_cell_grid"]
