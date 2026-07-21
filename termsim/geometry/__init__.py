"""Geometric primitives and queries (Layer 1, foundation).

Builds on ``termsim.math``. Provides shape value-types and pure geometric
queries shared by physics, collisions, and rendering.

Planned contents:
    * ``Shape`` protocol; ``Circle``, ``Rect``, ``Polygon``, ``Segment``, ``Ray``.
    * Queries: point containment, closest point, segment intersection, raycast,
      convex-hull, polygon area/centroid, support functions (for GJK).

Status: scaffolding — to be implemented after the renderer phase.
"""

from __future__ import annotations

__all__: list[str] = []
