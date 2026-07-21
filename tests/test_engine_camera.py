"""Tests for the camera and the engine orchestrator/render bridge."""

from __future__ import annotations

import io

from termsim.camera import Camera
from termsim.collisions import CircleCollider
from termsim.engine import Engine, Visual, VisualKind
from termsim.math import Transform, Vector2
from termsim.physics import PhysicsConfig, PhysicsSystem, RigidBody
from termsim.renderer import BrailleBackend, Color


def test_camera_world_screen_round_trip() -> None:
    camera = Camera(40, 40, position=Vector2(3.0, -2.0), zoom=2.0, rotation=0.5)
    world_point = Vector2(7.0, 5.0)
    screen = camera.world_to_screen(world_point)
    assert camera.screen_to_world(screen).is_close(world_point, tol=1e-9)


def test_camera_centers_position() -> None:
    camera = Camera(40, 20)
    assert camera.world_to_screen(Vector2(0.0, 0.0)).is_close(Vector2(20.0, 10.0))


def test_camera_follow_moves_toward_target() -> None:
    camera = Camera(40, 40, position=Vector2(0.0, 0.0))
    target = Vector2(10.0, 0.0)
    for _ in range(60):
        camera.follow(target, 1.0 / 60.0, smoothing=8.0)
    assert camera.position.distance_to(target) < 0.5


def test_camera_shake_decays() -> None:
    camera = Camera(40, 40)
    camera.add_shake(5.0)
    assert camera._shake_intensity == 5.0
    for _ in range(120):
        camera.update(1.0 / 60.0)
    assert camera._shake_intensity == 0.0


def test_engine_headless_simulates() -> None:
    engine = Engine(20, 10, backend=BrailleBackend())
    engine.add_system(PhysicsSystem(PhysicsConfig(gravity=Vector2(0.0, 20.0))))
    ball = engine.world.spawn(Transform(), RigidBody.dynamic(), CircleCollider())
    engine.run_headless(steps=30, dt=1.0 / 60.0)
    assert engine.world.get(ball, Transform).position.y > 0.0


def test_engine_render_frame_draws_visual() -> None:
    engine = Engine(20, 10, backend=BrailleBackend())
    engine.world.spawn(
        Transform(position=Vector2(0.0, 0.0)),
        Visual(kind=VisualKind.CIRCLE, radius=4.0, color=Color(200, 100, 50)),
    )
    surface = engine.render_frame()
    assert surface.width == 20 and surface.height == 10
    # The composed frame contains at least one non-blank glyph.
    assert any(ch != " " for ch in surface.to_text())


def test_engine_presents_to_stream() -> None:
    stream = io.StringIO()
    engine = Engine(
        12, 6, backend=BrailleBackend(), stream=stream, use_alt_screen=False
    )
    engine.world.spawn(
        Transform(position=Vector2(0.0, 0.0)),
        Visual(kind=VisualKind.CIRCLE, radius=3.0, color=Color(255, 255, 255)),
    )
    engine.render_frame()
    assert stream.getvalue() != ""
