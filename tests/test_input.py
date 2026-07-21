"""Tests for the terminal keyboard decoder (:mod:`termsim.ui.input`)."""

from __future__ import annotations

import pytest

from termsim.ui import parse_keys


# -- plain characters ---------------------------------------------------------
def test_printable_ascii_decodes_to_itself() -> None:
    assert parse_keys(b"aZ9!") == ["a", "Z", "9", "!"]


def test_utf8_multibyte_characters_decode() -> None:
    assert parse_keys("héλ▲".encode()) == ["h", "é", "λ", "▲"]


def test_invalid_utf8_bytes_are_dropped() -> None:
    assert parse_keys(b"a\xffb") == ["a", "b"]


# -- control keys -------------------------------------------------------------
@pytest.mark.parametrize(
    ("data", "expected"),
    [
        (b"\r", ["enter"]),
        (b"\n", ["enter"]),
        (b"\t", ["tab"]),
        (b"\x7f", ["backspace"]),
        (b"\x08", ["backspace"]),
        (b" ", ["space"]),
        (b"\x03", ["ctrl+c"]),
        (b"\x01", ["ctrl+a"]),
    ],
)
def test_control_bytes(data: bytes, expected: list[str]) -> None:
    assert parse_keys(data) == expected


# -- escape sequences ---------------------------------------------------------
def test_arrow_keys() -> None:
    assert parse_keys(b"\x1b[A\x1b[B\x1b[C\x1b[D") == ["up", "down", "right", "left"]


def test_ss3_arrows_and_home_end() -> None:
    assert parse_keys(b"\x1bOA\x1bOF\x1bOH") == ["up", "end", "home"]


def test_home_end_and_tilde_keys() -> None:
    assert parse_keys(b"\x1b[H\x1b[F\x1b[3~\x1b[5~\x1b[6~") == [
        "home",
        "end",
        "delete",
        "pageup",
        "pagedown",
    ]


def test_shifted_arrows_carry_modifier_prefix() -> None:
    assert parse_keys(b"\x1b[1;2A\x1b[1;2D") == ["shift+up", "shift+left"]
    assert parse_keys(b"\x1b[1;5C") == ["ctrl+right"]


def test_shift_tab() -> None:
    assert parse_keys(b"\x1b[Z") == ["shift+tab"]


def test_lone_escape_is_esc() -> None:
    assert parse_keys(b"\x1b") == ["esc"]
    assert parse_keys(b"a\x1b") == ["a", "esc"]


def test_unknown_csi_sequences_are_dropped() -> None:
    assert parse_keys(b"\x1b[99Xq") == ["q"]


def test_mixed_stream_in_order() -> None:
    assert parse_keys(b"c\x1b[Bk \x1b") == ["c", "down", "k", "space", "esc"]


def test_empty_input_yields_no_keys() -> None:
    assert parse_keys(b"") == []
