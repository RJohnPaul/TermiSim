"""Tests for the rendering pipeline."""

from __future__ import annotations

import io

import pytest

from termsim.renderer import (
    AsciiBackend,
    BrailleBackend,
    Canvas,
    Cell,
    Color,
    HalfBlockBackend,
    QuadrantBackend,
    Surface,
    TerminalRenderer,
    average_color,
    detect_backend,
)


def test_color_from_hex_and_sequences() -> None:
    color = Color.from_hex("#ff8000")
    assert (color.r, color.g, color.b) == (255, 128, 0)
    assert color.fg_sequence() == "\x1b[38;2;255;128;0m"
    assert color.bg_sequence() == "\x1b[48;2;255;128;0m"


def test_color_from_hex_invalid() -> None:
    with pytest.raises(ValueError):
        Color.from_hex("xyz")


def test_color_blend_and_average() -> None:
    black = Color(0, 0, 0)
    white = Color(255, 255, 255)
    assert black.blend(white, 0.5) == Color(128, 128, 128)
    assert average_color([Color(0, 0, 0), Color(100, 100, 100), None]) == Color(
        50, 50, 50
    )
    assert average_color([None, None]) is None


def test_surface_set_get_and_bounds() -> None:
    surface = Surface(3, 2)
    surface.set_char(1, 0, "A")
    assert surface.get(1, 0).char == "A"
    assert surface.in_bounds(2, 1)
    assert not surface.in_bounds(3, 0)
    with pytest.raises(IndexError):
        surface.get(3, 0)


def test_surface_text_layout() -> None:
    surface = Surface(3, 2)
    surface.set_char(0, 0, "X")
    surface.set_char(2, 1, "Y")
    assert surface.to_text() == "X  \n  Y"


def test_surface_out_of_bounds_writes_ignored() -> None:
    surface = Surface(2, 2)
    surface.set_char(5, 5, "Z")  # no error, simply clipped
    assert surface.to_text() == "  \n  "


def test_ascii_backend() -> None:
    backend = AsciiBackend()
    assert backend.render_cell([True], [Color(1, 2, 3)]).char == "#"
    assert backend.render_cell([False], [None]).char == " "


def test_halfblock_backend_cases() -> None:
    backend = HalfBlockBackend()
    red = Color(255, 0, 0)
    blue = Color(0, 0, 255)
    both = backend.render_cell([True, True], [red, blue])
    assert both.char == "▀" and both.fg == red and both.bg == blue
    assert backend.render_cell([True, False], [red, None]).char == "▀"
    assert backend.render_cell([False, True], [None, blue]).char == "▄"
    assert backend.render_cell([False, False], [None, None]).char == " "


def test_quadrant_backend_full_and_empty() -> None:
    backend = QuadrantBackend()
    full = backend.render_cell([True, True, True, True], [Color(9, 9, 9)] * 4)
    assert full.char == "█"
    assert backend.render_cell([False] * 4, [None] * 4).char == " "
    top_left = backend.render_cell(
        [True, False, False, False], [Color(1, 1, 1), None, None, None]
    )
    assert top_left.char == "▘"


def test_braille_backend_single_and_full() -> None:
    backend = BrailleBackend()
    # First dot (top-left) is bit 0x01 -> U+2801.
    single = backend.render_cell(
        [True, False, False, False, False, False, False, False],
        [Color(5, 5, 5)] + [None] * 7,
    )
    assert single.char == chr(0x2801)
    full = backend.render_cell([True] * 8, [Color(5, 5, 5)] * 8)
    assert full.char == chr(0x28FF)  # all 8 dots


def test_canvas_braille_dimensions_and_compose() -> None:
    canvas = Canvas(cols=2, rows=2, backend=BrailleBackend())
    assert (canvas.pixel_width, canvas.pixel_height) == (4, 8)
    for px in range(canvas.pixel_width):
        for py in range(canvas.pixel_height):
            canvas.set_pixel(px, py)
    surface = canvas.compose()
    assert surface.to_text() == "⣿⣿\n⣿⣿"


def test_canvas_line_and_clear() -> None:
    canvas = Canvas(cols=4, rows=1, backend=AsciiBackend())
    canvas.draw_line(0, 0, 3, 0, Color(1, 1, 1))
    assert canvas.compose().to_text() == "####"
    canvas.clear()
    assert canvas.compose().to_text() == "    "


def test_canvas_filled_rect() -> None:
    canvas = Canvas(cols=3, rows=3, backend=AsciiBackend())
    canvas.draw_rect(0, 0, 3, 3, Color(1, 1, 1), fill=True)
    assert canvas.compose().to_text() == "###\n###\n###"


def test_detect_backend_force_and_env() -> None:
    assert detect_backend(force="ascii").name == "ascii"
    assert detect_backend({"TERMSIM_BACKEND": "quadrant"}).name == "quadrant"
    assert detect_backend({"TERM": "dumb"}).name == "ascii"
    assert detect_backend({"LANG": "en_US.UTF-8"}).name == "braille"


def test_detect_backend_unknown() -> None:
    with pytest.raises(ValueError):
        detect_backend(force="nonsense")


def test_terminal_renderer_diff_then_noop() -> None:
    stream = io.StringIO()
    renderer = TerminalRenderer(3, 1, stream, use_alt_screen=False)
    surface = renderer.blank_surface()
    surface.set_char(1, 0, "X", fg=Color(255, 0, 0))
    first = renderer.present(surface)
    assert "X" in first
    assert "\x1b[1;2H" in first  # cursor move to row 1, col 2
    # Presenting the identical surface again produces no output.
    assert renderer.present(surface) == ""


def test_terminal_renderer_partial_update() -> None:
    stream = io.StringIO()
    renderer = TerminalRenderer(3, 1, stream, use_alt_screen=False)
    surface = renderer.blank_surface()
    surface.set_char(0, 0, "A")
    renderer.present(surface)
    surface.set_char(2, 0, "B")
    delta = renderer.present(surface)
    assert "B" in delta and "A" not in delta


def test_terminal_renderer_dimension_guard() -> None:
    renderer = TerminalRenderer(2, 2, io.StringIO())
    with pytest.raises(ValueError):
        renderer.present(Surface(3, 3))


def test_cell_equality_drives_diff() -> None:
    assert Cell("A") == Cell("A")
    assert Cell("A", fg=Color(1, 1, 1)) != Cell("A")
