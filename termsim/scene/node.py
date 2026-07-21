"""Scene-graph node.

A thin hierarchy layer: each node has a *local* :class:`Transform` and computes
its *world* transform by composing its parent's. Trees are the natural model for
cameras, grouped sprites, and UI, where moving a parent should move its children.

World transforms are derived (via matrix composition) rather than stored, so
there is a single source of truth (the local transforms) and no cache to
invalidate incorrectly.
"""

from __future__ import annotations

import math
from collections.abc import Iterator

from termsim.math import Matrix3, Transform, Vector2


class Node:
    """A node in a 2D scene graph."""

    __slots__ = ("children", "layer", "local", "name", "parent", "visible")

    def __init__(self, name: str = "", local: Transform | None = None) -> None:
        self.name = name
        self.local = local if local is not None else Transform()
        self.children: list[Node] = []
        self.parent: Node | None = None
        self.visible = True
        self.layer = 0

    def add_child(self, node: Node) -> Node:
        """Attach ``node`` as a child and return it.

        Raises:
            ValueError: if ``node`` already has a parent.
        """
        if node.parent is not None:
            raise ValueError("node already has a parent")
        node.parent = self
        self.children.append(node)
        return node

    def remove_child(self, node: Node) -> None:
        """Detach ``node`` (no error if it is not a child)."""
        if node in self.children:
            self.children.remove(node)
            node.parent = None

    def local_matrix(self) -> Matrix3:
        """The node's own transform matrix (ignoring ancestors)."""
        return self.local.to_matrix()

    def world_matrix(self) -> Matrix3:
        """The composed world matrix (parent's world times this local)."""
        if self.parent is None:
            return self.local_matrix()
        return self.parent.world_matrix() @ self.local_matrix()

    def world_position(self) -> Vector2:
        """World-space position of the node's origin."""
        return self.world_matrix().transform_point(Vector2.zero())

    def world_rotation(self) -> float:
        """World-space rotation in radians (extracted from the world matrix)."""
        matrix = self.world_matrix()
        return math.atan2(matrix.b, matrix.a)

    def is_visible(self) -> bool:
        """True only if this node and every ancestor is visible."""
        node: Node | None = self
        while node is not None:
            if not node.visible:
                return False
            node = node.parent
        return True

    def traverse(self) -> Iterator[Node]:
        """Yield this node then all descendants in pre-order."""
        yield self
        for child in self.children:
            yield from child.traverse()

    def find(self, name: str) -> Node | None:
        """Return the first descendant (or self) with ``name``, else ``None``."""
        for node in self.traverse():
            if node.name == name:
                return node
        return None

    def depth(self) -> int:
        """Number of ancestors above this node (root is 0)."""
        count = 0
        node = self.parent
        while node is not None:
            count += 1
            node = node.parent
        return count


__all__ = ["Node"]
