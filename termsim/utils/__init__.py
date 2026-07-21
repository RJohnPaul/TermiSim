"""Shared utilities (Layer 1, foundation).

Cross-cutting helpers with no domain knowledge: object pooling for allocation
reuse and a uniform spatial hash for broad-phase queries. (The spatial hash
imports :mod:`termsim.ecs` for the ``Entity`` type alias only.)
"""

from __future__ import annotations

from .pool import ObjectPool
from .spatial_hash import SpatialHash

__all__ = ["ObjectPool", "SpatialHash"]
