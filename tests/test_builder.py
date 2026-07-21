"""Tests for the interactive animation builder (:mod:`termsim.builder`)."""

from __future__ import annotations

import io
from pathlib import Path

import pytest

from termsim.builder import (
    BuilderApp,
    Item,
    Keyframe,
    Project,
    color_to_hex,
    compose_frame,
    play,
    script_source,
    write_script,
)
from termsim.renderer import Color


def make_item(*keyframes: Keyframe) -> Item:
    item = Item(kind="circle", name="ball")
    for kf in keyframes:
        item.set_keyframe(kf)
    return item


def small_app(duration: float = 2.0) -> BuilderApp:
    return BuilderApp(Project(cols=40, rows=12, duration=duration))


# -- model: keyframes and sampling -------------------------------------------
def test_sample_clamps_before_and_after_keyframes() -> None:
    item = make_item(Keyframe(1.0, 10.0, 20.0, 4.0), Keyframe(2.0, 30.0, 20.0, 4.0))
    assert item.sample(0.0).x == 10.0
    assert item.sample(9.0).x == 30.0


def test_sample_interpolates_linearly_between_keyframes() -> None:
    item = make_item(Keyframe(0.0, 0.0, 0.0, 2.0), Keyframe(1.0, 10.0, 20.0, 6.0))
    mid = item.sample(0.5)
    assert mid.x == pytest.approx(5.0)
    assert mid.y == pytest.approx(10.0)
    assert mid.size == pytest.approx(4.0)


def test_sample_applies_the_later_keyframes_easing() -> None:
    item = make_item(
        Keyframe(0.0, 0.0, 0.0, 1.0),
        Keyframe(1.0, 10.0, 0.0, 1.0, easing="in_quad"),
    )
    # in_quad: t*t, so halfway through time is only a quarter of the way there.
    assert item.sample(0.5).x == pytest.approx(2.5)


def test_sample_blends_colors() -> None:
    item = make_item(
        Keyframe(0.0, 0.0, 0.0, 1.0, color="#000000"),
        Keyframe(1.0, 0.0, 0.0, 1.0, color="#ff0000"),
    )
    assert item.sample(0.5).color == Color(128, 0, 0)


def test_sample_without_keyframes_raises() -> None:
    with pytest.raises(ValueError):
        Item(kind="circle", name="empty").sample(0.0)


def test_set_keyframe_replaces_at_same_instant_and_stays_sorted() -> None:
    item = make_item(Keyframe(1.0, 1.0, 1.0, 1.0), Keyframe(0.0, 0.0, 0.0, 1.0))
    assert [kf.time for kf in item.keyframes] == [0.0, 1.0]
    item.set_keyframe(Keyframe(1.0, 99.0, 1.0, 1.0))
    assert len(item.keyframes) == 2
    assert item.keyframes[1].x == 99.0


def test_write_state_updates_existing_keyframe_preserving_easing() -> None:
    item = make_item(Keyframe(1.0, 1.0, 1.0, 1.0, easing="out_bounce"))
    state = item.sample(1.0)
    state.x = 50.0
    item.write_state(1.0, state)
    assert len(item.keyframes) == 1
    assert item.keyframes[0].x == 50.0
    assert item.keyframes[0].easing == "out_bounce"


def test_remove_keyframe_refuses_to_remove_the_last_one() -> None:
    item = make_item(Keyframe(0.0, 0.0, 0.0, 1.0), Keyframe(1.0, 1.0, 0.0, 1.0))
    assert item.remove_keyframe(1.0)
    assert not item.remove_keyframe(0.0)
    assert len(item.keyframes) == 1


def test_color_to_hex_round_trips() -> None:
    assert color_to_hex(Color.from_hex("#4884ff")) == "#4884ff"


# -- model: persistence -------------------------------------------------------
def test_project_json_round_trip(tmp_path: Path) -> None:
    project = Project(name="demo", cols=50, rows=15, duration=3.0)
    item = make_item(
        Keyframe(0.0, 5.0, 6.0, 3.0, color="#ff4040", easing="linear"),
        Keyframe(2.0, 40.0, 30.0, 6.0, color="#40ff60", easing="out_elastic"),
    )
    item.text = ""
    project.items.append(item)
    project.items.append(Item(kind="text", name="label", text='hello "world"'))

    path = tmp_path / "demo.json"
    project.save(path)
    loaded = Project.load(path)

    assert loaded.to_dict() == project.to_dict()
    assert loaded.items[0].keyframes[1].easing == "out_elastic"
    assert loaded.items[1].text == 'hello "world"'


def test_from_dict_rejects_unknown_kinds() -> None:
    with pytest.raises(ValueError):
        Project.from_dict({"items": [{"kind": "sphere", "name": "x"}]})


# -- rendering and playback ---------------------------------------------------
def test_compose_frame_draws_a_shape() -> None:
    project = Project(cols=20, rows=10)
    project.items.append(make_item(Keyframe(0.0, 20.0, 20.0, 4.0, color="#ffffff")))
    surface = compose_frame(project, 0.0)
    assert any(
        not surface.get(x, y).is_empty()
        for y in range(surface.height)
        for x in range(surface.width)
    )


def test_compose_frame_overlays_text_items() -> None:
    project = Project(cols=20, rows=10)
    label = Item(kind="text", name="label", text="hi")
    label.set_keyframe(Keyframe(0.0, 20.0, 20.0, 1.0, color="#ffffff"))
    project.items.append(label)
    text = compose_frame(project, 0.0).to_text()
    assert "hi" in text


def test_play_static_writes_a_frame_and_caption() -> None:
    project = Project(name="demo", cols=20, rows=10, duration=1.0)
    project.items.append(make_item(Keyframe(0.0, 20.0, 20.0, 4.0)))
    stream = io.StringIO()
    play(project, stream)  # StringIO is not a TTY, so this takes the static path
    output = stream.getvalue()
    assert "demo" in output
    assert len(output.splitlines()) >= 10


def test_play_animated_emits_escape_sequences() -> None:
    project = Project(cols=16, rows=8, duration=0.1, fps=10)
    project.items.append(
        make_item(Keyframe(0.0, 2.0, 2.0, 2.0), Keyframe(0.1, 28.0, 24.0, 2.0))
    )
    stream = io.StringIO()
    play(project, stream, animate=True, loops=1)
    assert "\x1b[?1049h" in stream.getvalue()  # entered the alt screen
    assert "\x1b[?1049l" in stream.getvalue()  # and left it again


# -- export --------------------------------------------------------------------
def test_exported_script_compiles_and_embeds_the_project(tmp_path: Path) -> None:
    project = Project(name="rocket", cols=30, rows=10)
    project.items.append(make_item(Keyframe(0.0, 5.0, 5.0, 2.0)))
    path = tmp_path / "rocket.py"
    write_script(project, path)
    source = path.read_text(encoding="utf-8")
    compile(source, str(path), "exec")
    assert "rocket" in source
    assert "play(" in source


def test_exported_script_survives_quotes_in_text_items() -> None:
    project = Project(name="quoted")
    label = Item(kind="text", name="label", text='it\'s "fine"')
    label.set_keyframe(Keyframe(0.0, 4.0, 4.0, 1.0))
    project.items.append(label)
    compile(script_source(project), "quoted.py", "exec")


# -- the interactive app -------------------------------------------------------
def test_add_circle_selects_it_and_creates_one_keyframe() -> None:
    app = small_app()
    app.handle_key("c")
    assert len(app.project.items) == 1
    item = app.project.items[0]
    assert item.kind == "circle"
    assert app.selected == 0
    assert len(item.keyframes) == 1
    assert item.keyframes[0].x == float(app.cursor_x)


def test_grab_and_drag_moves_the_item_via_autokey() -> None:
    app = small_app()
    app.handle_key("c")
    app.handle_key("g")
    start_x = app.project.items[0].keyframes[0].x
    for _ in range(3):
        app.handle_key("right")
    assert app.project.items[0].keyframes[0].x == start_x + 3


def test_drag_at_a_later_time_creates_a_second_keyframe() -> None:
    app = small_app()
    app.handle_key("c")
    app.handle_key("g")
    app.handle_key(".")  # scrub to 0.1s
    app.handle_key("right")
    item = app.project.items[0]
    assert [kf.time for kf in item.keyframes] == [0.0, 0.1]
    assert item.keyframes[1].x == item.keyframes[0].x + 1


def test_moving_without_grab_only_moves_the_cursor() -> None:
    app = small_app()
    app.handle_key("c")
    x_before = app.project.items[0].keyframes[0].x
    app.handle_key("right")
    assert app.project.items[0].keyframes[0].x == x_before
    assert app.cursor_x == x_before + 1


def test_resize_and_recolor_write_to_the_keyframe() -> None:
    app = small_app()
    app.handle_key("b")
    kf = app.project.items[0].keyframes[0]
    size, color = kf.size, kf.color
    app.handle_key("+")
    app.handle_key("]")
    assert kf.size == size + 1
    assert kf.color != color


def test_keyframe_and_remove_keyframe_keys() -> None:
    app = small_app()
    app.handle_key("c")
    app.handle_key(".")
    app.handle_key("k")
    assert len(app.project.items[0].keyframes) == 2
    app.handle_key("x")
    assert len(app.project.items[0].keyframes) == 1


def test_easing_cycles_on_the_next_keyframe() -> None:
    app = small_app()
    app.handle_key("c")
    app.handle_key(".")
    app.handle_key("k")
    app.handle_key("0")  # back to the start; next keyframe is at 0.1s
    app.handle_key("e")
    assert app.project.items[0].keyframes[1].easing != "linear"


def test_easing_needs_a_later_keyframe() -> None:
    app = small_app()
    app.handle_key("c")
    app.handle_key("e")
    assert app.project.items[0].keyframes[0].easing == "linear"
    assert "keyframe" in app.message


def test_tab_selects_first_item_then_cycles() -> None:
    app = small_app()
    app.handle_key("c")
    app.handle_key("b")
    app.handle_key("esc")
    app.handle_key("tab")
    assert app.selected == 0
    app.handle_key("tab")
    assert app.selected == 1
    app.handle_key("shift+tab")
    assert app.selected == 0


def test_delete_item() -> None:
    app = small_app()
    app.handle_key("c")
    app.handle_key("d")
    assert app.project.items == []
    assert app.selected is None


def test_scrub_clamps_to_the_timeline() -> None:
    app = small_app(duration=0.3)
    app.handle_key(",")
    assert app.playhead == 0.0
    for _ in range(9):
        app.handle_key(".")
    assert app.playhead == pytest.approx(0.3)


def test_space_toggles_playback_and_tick_wraps() -> None:
    app = small_app(duration=1.0)
    app.handle_key("space")
    assert app.playing
    app.tick(0.4)
    assert app.playhead == pytest.approx(0.4)
    app.tick(0.8)
    assert app.playhead == pytest.approx(0.2)
    app.handle_key("space")
    assert not app.playing


def test_duration_keys_adjust_and_clamp_playhead() -> None:
    app = small_app(duration=1.0)
    app.handle_key("end")
    app.handle_key("<")
    assert app.project.duration == 0.5
    assert app.playhead == 0.5
    app.handle_key(">")
    assert app.project.duration == 1.0


def test_text_prompt_flow_adds_a_text_item() -> None:
    app = small_app()
    app.handle_key("t")
    assert app.prompt is not None
    for key in ("h", "i", "space", "backspace", "!"):
        app.handle_key(key)
    app.handle_key("enter")
    assert app.prompt is None
    assert app.project.items[0].kind == "text"
    assert app.project.items[0].text == "hi!"


def test_prompt_escape_cancels() -> None:
    app = small_app()
    app.handle_key("t")
    app.handle_key("x")
    app.handle_key("esc")
    assert app.prompt is None
    assert app.project.items == []


def test_save_prompt_writes_a_loadable_project(tmp_path: Path) -> None:
    app = small_app()
    app.handle_key("c")
    app.handle_key("S")
    assert app.prompt is not None
    app.prompt.buffer = str(tmp_path / "anim.json")
    app.handle_key("enter")
    loaded = Project.load(tmp_path / "anim.json")
    assert len(loaded.items) == 1
    app.handle_key("s")  # plain save now reuses the remembered path
    assert "saved" in app.message


def test_undo_removes_an_added_item_and_redo_restores_it() -> None:
    app = small_app()
    app.handle_key("c")
    app.handle_key("u")
    assert app.project.items == []
    app.handle_key("U")
    assert len(app.project.items) == 1
    assert app.project.items[0].kind == "circle"


def test_undo_reverts_a_whole_grab_drag_as_one_step() -> None:
    app = small_app()
    app.handle_key("c")
    start_x = app.project.items[0].keyframes[0].x
    app.handle_key("g")
    for _ in range(3):
        app.handle_key("right")
    app.handle_key("u")
    assert app.project.items[0].keyframes[0].x == start_x


def test_undo_with_empty_history_reports_and_keeps_state() -> None:
    app = small_app()
    app.handle_key("u")
    assert "nothing to undo" in app.message
    app.handle_key("U")
    assert "nothing to redo" in app.message


def test_new_edit_clears_the_redo_stack() -> None:
    app = small_app()
    app.handle_key("c")
    app.handle_key("u")
    app.handle_key("b")
    app.handle_key("U")
    assert "nothing to redo" in app.message
    assert app.project.items[0].kind == "box"


def test_duplicate_creates_an_offset_copy_and_selects_it() -> None:
    app = small_app()
    app.handle_key("c")
    app.handle_key("D")
    assert len(app.project.items) == 2
    original, copy = app.project.items
    assert app.selected == 1
    assert copy.name != original.name
    assert copy.keyframes[0].x == original.keyframes[0].x + 4


def test_rename_prompt_renames_the_selected_item() -> None:
    app = small_app()
    app.handle_key("c")
    app.handle_key("r")
    assert app.prompt is not None
    app.prompt.buffer = "hero"
    app.handle_key("enter")
    assert app.project.items[0].name == "hero"


def test_keyframe_navigation_jumps_between_keyframes() -> None:
    app = small_app()
    app.handle_key("c")
    for _ in range(5):
        app.handle_key(".")
    app.handle_key("k")  # keyframes now at 0.0 and 0.5
    app.handle_key("0")
    app.handle_key("n")
    assert app.playhead == pytest.approx(0.5)
    app.handle_key("p")
    assert app.playhead == pytest.approx(0.0)
    app.handle_key("p")
    assert "no keyframe that way" in app.message


def test_playback_speed_scales_tick() -> None:
    app = small_app(duration=2.0)
    app.handle_key("v")  # 1.0 -> 2.0
    assert app.speed == 2.0
    app.handle_key("space")
    app.tick(0.5)
    assert app.playhead == pytest.approx(1.0)


def test_onion_skin_toggles_and_draws_ghost_keyframes() -> None:
    app = small_app()
    app.handle_key("c")
    app.handle_key(".")
    app.handle_key("g")
    for _ in range(6):
        app.handle_key("right")
    app.handle_key("g")

    def lit_stage_cells() -> int:
        stage = app.render().to_text().splitlines()[: app.project.rows]
        return sum(1 for row in stage for ch in row if ch.strip())

    lit_before = lit_stage_cells()
    app.handle_key("o")
    assert app.onion
    assert lit_stage_cells() > lit_before


def test_quit_key_stops_the_app() -> None:
    app = small_app()
    app.handle_key("q")
    assert not app.running


def test_render_produces_full_ui_with_chrome() -> None:
    app = small_app()
    app.handle_key("c")
    app.handle_key(".")  # move the playhead off the keyframe so both markers show
    surface = app.render()
    assert surface.width == app.width
    assert surface.height == app.project.rows + 3
    text = surface.to_text()
    assert "EDIT" in text  # status line
    assert "●" in text  # playhead on the ruler
    assert "◆" in text  # the new item's keyframe marker


def test_help_overlay_toggles_and_any_key_closes() -> None:
    app = small_app()
    app.handle_key("?")
    assert app.help_visible
    assert "animation builder" in app.render().to_text()
    app.handle_key("z")
    assert not app.help_visible
    assert len(app.project.items) == 0  # the closing key was swallowed
