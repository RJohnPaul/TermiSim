"""Tests for the scene graph."""

from __future__ import annotations

import math

import pytest

from termsim.math import Transform, Vector2
from termsim.scene import Node


def test_hierarchy_and_depth() -> None:
    root = Node("root")
    child = root.add_child(Node("child"))
    grandchild = child.add_child(Node("grandchild"))
    assert child.parent is root
    assert grandchild.depth() == 2
    assert root.depth() == 0
    assert [n.name for n in root.traverse()] == ["root", "child", "grandchild"]


def test_double_parent_raises() -> None:
    a = Node("a")
    b = Node("b")
    a.add_child(b)
    with pytest.raises(ValueError):
        Node("c").add_child(b)


def test_world_position_composes_translation() -> None:
    root = Node("root", Transform(position=Vector2(10.0, 0.0)))
    child = root.add_child(Node("child", Transform(position=Vector2(5.0, 0.0))))
    assert child.world_position().is_close(Vector2(15.0, 0.0))


def test_world_position_with_parent_rotation() -> None:
    root = Node("root", Transform(rotation=math.pi / 2.0))
    child = root.add_child(Node("child", Transform(position=Vector2(1.0, 0.0))))
    # Rotating the parent 90deg sends the child's local +x to +y.
    assert child.world_position().is_close(Vector2(0.0, 1.0), tol=1e-9)


def test_world_rotation_accumulates() -> None:
    root = Node("root", Transform(rotation=0.5))
    child = root.add_child(Node("child", Transform(rotation=0.3)))
    assert child.world_rotation() == pytest.approx(0.8)


def test_visibility_inherits() -> None:
    root = Node("root")
    child = root.add_child(Node("child"))
    assert child.is_visible()
    root.visible = False
    assert not child.is_visible()


def test_remove_child_and_find() -> None:
    root = Node("root")
    child = root.add_child(Node("target"))
    assert root.find("target") is child
    root.remove_child(child)
    assert child.parent is None
    assert root.find("target") is None
