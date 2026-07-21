"""Tests for the plugin system and the physics-aware UI widgets."""

from __future__ import annotations

import pytest

from termsim.math import Vector2
from termsim.plugins import Registry, apply_plugin, load_plugins
from termsim.renderer import Surface
from termsim.ui import Button, Notification, draw_text


# -- plugins ----------------------------------------------------------------
def test_registry_registers_and_rejects_duplicates() -> None:
    registry = Registry()
    registry.register_preset("fire", lambda: "fire-emitter")
    assert registry.presets["fire"]() == "fire-emitter"
    with pytest.raises(ValueError):
        registry.register_preset("fire", lambda: "again")


def test_apply_callable_plugin() -> None:
    registry = Registry()

    def plugin(reg: Registry) -> None:
        reg.register_factory("widget", lambda: 42)

    apply_plugin(plugin, registry)
    assert registry.factories["widget"]() == 42


def test_apply_object_plugin_with_register_method() -> None:
    registry = Registry()

    class MyPlugin:
        name = "mine"

        def register(self, reg: Registry) -> None:
            reg.register_component("blob", dict)

    apply_plugin(MyPlugin(), registry)
    assert registry.components["blob"] is dict


def test_apply_class_plugin_is_instantiated() -> None:
    registry = Registry()

    class Plugin:
        def register(self, reg: Registry) -> None:
            reg.register_system("noop", lambda w, dt: None)

    apply_plugin(Plugin, registry)
    assert "noop" in registry.systems


def test_apply_invalid_plugin_raises() -> None:
    with pytest.raises(TypeError):
        apply_plugin(object(), Registry())


def test_load_plugins_with_explicit_list() -> None:
    registry = Registry()

    class Named:
        name = "alpha"

        def register(self, reg: Registry) -> None:
            reg.register_factory("a", lambda: 1)

    names = load_plugins(
        registry, plugins=[Named(), lambda reg: reg.register_factory("b", lambda: 2)]
    )
    assert names == ["alpha", "plugin_1"]
    assert "a" in registry.factories and "b" in registry.factories


# -- ui widgets -------------------------------------------------------------
def test_draw_text() -> None:
    surface = Surface(10, 1)
    draw_text(surface, 2, 0, "hi")
    assert surface.to_text() == "  hi      "


def test_notification_slides_in_then_dismisses() -> None:
    note = Notification(
        "saved", home=Vector2(5.0, 0.0), offscreen=Vector2(40.0, 0.0), hold=0.2
    )
    # Far from home initially.
    assert note.position.distance_to(Vector2(5.0, 0.0)) > 10.0
    for _ in range(600):
        note.update(1.0 / 60.0)
        if note.done:
            break
    assert note.done
    assert note.position.distance_to(Vector2(40.0, 0.0)) < 1.0


def test_button_click_and_animation() -> None:
    clicks: list[int] = []
    button = Button(
        "OK", x=2, y=2, width=8, height=3, on_click=lambda: clicks.append(1)
    )
    assert not button.click(0, 0)  # outside
    assert button.click(3, 3)  # inside
    assert clicks == [1]
    # The press snapped the scale below 1; it springs back toward 1.
    assert button.scale < 1.0
    for _ in range(120):
        button.update(1.0 / 60.0)
    assert button.scale == pytest.approx(1.0, abs=1e-2)


def test_button_draw_has_border() -> None:
    surface = Surface(12, 4)
    Button("Go", x=0, y=0, width=8, height=3).draw(surface)
    text = surface.to_text()
    assert "┌" in text and "┘" in text and "Go" in text
