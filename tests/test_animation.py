"""Tests for the animation engine (easings, tweens, timelines)."""

from __future__ import annotations

import pytest

from termsim.animation import (
    EASINGS,
    Timeline,
    Tween,
    Tweener,
    ease_in_out_quad,
    ease_out_bounce,
    linear,
)


def test_easings_endpoints() -> None:
    # Every easing must map 0 -> ~0 and 1 -> ~1.
    for name, fn in EASINGS.items():
        assert fn(0.0) == pytest.approx(0.0, abs=1e-9), name
        assert fn(1.0) == pytest.approx(1.0, abs=1e-9), name


def test_linear_midpoint() -> None:
    assert linear(0.5) == 0.5
    assert ease_in_out_quad(0.5) == pytest.approx(0.5)


def test_bounce_out_stays_in_range() -> None:
    for i in range(101):
        t = i / 100.0
        assert 0.0 <= ease_out_bounce(t) <= 1.0


def test_tween_drives_value() -> None:
    captured: list[float] = []
    tween = Tween(captured.append, 0.0, 10.0, duration=1.0, easing=linear)
    finished = tween.update(0.5)
    assert not finished
    assert captured[-1] == pytest.approx(5.0)
    assert tween.update(0.5)
    assert captured[-1] == pytest.approx(10.0)
    assert tween.done


def test_tween_delay() -> None:
    captured: list[float] = []
    tween = Tween(captured.append, 0.0, 1.0, duration=1.0, delay=0.5)
    tween.update(0.25)  # still inside the delay
    assert captured == []
    tween.update(0.5)  # 0.25 into the active window
    assert captured[-1] == pytest.approx(0.25)


def test_tween_on_complete() -> None:
    flag: list[bool] = []
    tween = Tween(lambda _v: None, 0.0, 1.0, duration=0.1)
    tween.on_complete = lambda: flag.append(True)
    tween.update(0.2)
    assert flag == [True]


def test_tweener_drops_finished() -> None:
    tweener = Tweener()
    tweener.to(lambda _v: None, 0.0, 1.0, 0.1)
    tweener.to(lambda _v: None, 0.0, 1.0, 1.0)
    assert len(tweener) == 2
    tweener.update(0.2)
    assert len(tweener) == 1  # the short one finished and was dropped


def test_timeline_sequences_tweens() -> None:
    log: list[str] = []
    timeline = Timeline()
    timeline.add(
        Tween(lambda _v: None, 0.0, 1.0, 1.0, on_complete=lambda: log.append("a"))
    )
    timeline.add(
        Tween(lambda _v: None, 0.0, 1.0, 1.0, on_complete=lambda: log.append("b"))
    )
    assert timeline.duration == pytest.approx(2.0)
    for _ in range(30):
        timeline.update(0.1)
    assert log == ["a", "b"]
