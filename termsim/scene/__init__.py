"""Scene graph (Layer 3).

A hierarchical layer over local transforms: nodes parent/child, and each node's
world transform is composed from its ancestors. Natural for cameras, grouped
animation, and UI layouts.
"""

from __future__ import annotations

from .node import Node

__all__ = ["Node"]
