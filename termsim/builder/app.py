"""The interactive animation builder: an editor TUI over the project model.

The app is deliberately split along an I/O seam: :meth:`BuilderApp.handle_key`,
:meth:`BuilderApp.tick`, and :meth:`BuilderApp.render` are pure state
transitions and drawing (fully headless-testable), while :meth:`BuilderApp.run`
merely wires them to :class:`~termsim.ui.RawTerminal` input and a
:class:`~termsim.renderer.TerminalRenderer`.

Editing follows the auto-key convention of animation tools: moving, resizing,
or recoloring an item writes to the keyframe under the playhead, creating one
there if needed. Scrub, tweak, scrub, tweak — playback interpolates between
whatever you left behind, with the easing named on each keyframe.
"""

from __future__ import annotations

import shutil
import sys
import time as _time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import TextIO

from termsim.animation import EASINGS
from termsim.math import clamp
from termsim.renderer import BrailleBackend, Canvas, Color, Surface, TerminalRenderer
from termsim.ui import RawTerminal, draw_text

from .export import write_script
from .model import TIME_EPSILON, Item, ItemState, Keyframe, Project, color_to_hex
from .render import draw_items, overlay_text_items

#: Colors offered by ``[`` / ``]``, and assigned round-robin to new items.
PALETTE: tuple[str, ...] = (
    "#4884ff",
    "#ff4040",
    "#40ff60",
    "#ffd640",
    "#40e0ff",
    "#e060ff",
    "#ff9638",
    "#ffffff",
)

EASING_NAMES: tuple[str, ...] = tuple(EASINGS)

#: Rows of chrome below the stage: timeline ruler, status line, key hints.
CHROME_ROWS = 3
SCRUB_STEP = 0.1

#: Most snapshots kept for undo before the oldest are dropped.
UNDO_LIMIT = 100

#: Playback rates cycled by ``v`` (1.0 is real time).
SPEEDS: tuple[float, ...] = (0.25, 0.5, 1.0, 2.0)

_CHROME = Color(200, 205, 215)
_DIM = Color(110, 118, 132)
_GHOST = Color(70, 76, 90)
_ACCENT = Color(64, 224, 255)
_WHITE = Color(245, 245, 250)
_HELP_BG = Color(24, 28, 38)

#: Cursor movement keys to pixel deltas (shifted arrows jump).
_MOVES = {
    "up": (0, -1),
    "down": (0, 1),
    "left": (-1, 0),
    "right": (1, 0),
    "shift+up": (0, -4),
    "shift+down": (0, 4),
    "shift+left": (-4, 0),
    "shift+right": (4, 0),
}

_HELP_LINES = (
    "TermSim animation builder",
    "",
    "arrows        move cursor (shift = faster)",
    "c / b / t     add circle / box / text at cursor",
    "tab           select next item, esc deselects",
    "g             grab: arrows drag the item (auto-keys)",
    "+ / -         grow / shrink    [ / ]  recolor",
    "k / x         add / remove keyframe at playhead",
    "n / p         jump to next / previous keyframe",
    "e             cycle easing into the next keyframe",
    "u / U         undo / redo",
    "D / r         duplicate / rename selected item",
    "o             toggle onion-skin ghosts",
    "space         play / pause     , / .  step time",
    "v             cycle playback speed",
    "0 / end       jump to start / end of timeline",
    "< / >         shorten / lengthen the animation",
    "d             delete selected item",
    "s / S         save / save as   w  export script",
    "q             quit",
    "",
    "press any key to close",
)


@dataclass(slots=True)
class Prompt:
    """A one-line modal text input shown in place of the status line."""

    kind: str
    label: str
    buffer: str = ""


class BuilderApp:
    """Interactive editor state: one project, a cursor, and a playhead."""

    __slots__ = (
        "_counter",
        "_redo",
        "_undo",
        "canvas",
        "cursor_x",
        "cursor_y",
        "grabbed",
        "help_visible",
        "message",
        "onion",
        "path",
        "playhead",
        "playing",
        "project",
        "prompt",
        "running",
        "selected",
        "speed",
    )

    def __init__(self, project: Project | None = None, *, path: Path | None = None):
        self.project = project if project is not None else Project()
        self.path = path
        self.canvas = Canvas(self.project.cols, self.project.rows, BrailleBackend())
        self.cursor_x = self.canvas.pixel_width // 2
        self.cursor_y = self.canvas.pixel_height // 2
        self.selected: int | None = None
        self.grabbed = False
        self.playing = False
        self.playhead = 0.0
        self.speed = 1.0
        self.onion = False
        self.help_visible = False
        self.prompt: Prompt | None = None
        self.message = "press ? for help"
        self.running = True
        self._counter = len(self.project.items)
        self._undo: list[dict[str, object]] = []
        self._redo: list[dict[str, object]] = []

    @classmethod
    def for_terminal(
        cls, project: Project | None = None, *, path: Path | None = None
    ) -> BuilderApp:
        """Build an app sized to the current terminal (for new projects)."""
        size = shutil.get_terminal_size((80, 24))
        cols = int(clamp(size.columns, 40, 120))
        rows = int(clamp(size.lines, 14, 44))
        if project is None:
            project = Project(cols=cols, rows=rows - CHROME_ROWS)
        return cls(project, path=path)

    # ------------------------------------------------------------------ state

    @property
    def width(self) -> int:
        """Total UI width in cells."""
        return self.project.cols

    @property
    def height(self) -> int:
        """Total UI height in cells (stage plus chrome)."""
        return self.project.rows + CHROME_ROWS

    @property
    def selected_item(self) -> Item | None:
        """The currently selected item, if any."""
        if self.selected is None or not (0 <= self.selected < len(self.project.items)):
            return None
        return self.project.items[self.selected]

    def _key_time(self) -> float:
        return round(self.playhead, 3)

    # ------------------------------------------------------------- key events

    def handle_key(self, key: str) -> None:
        """Apply one named key (as produced by :func:`termsim.ui.parse_keys`)."""
        if self.prompt is not None:
            self._prompt_key(key)
            return
        if self.help_visible:
            self.help_visible = False
            return
        if key in _MOVES:
            self._move(*_MOVES[key])
        elif key in ("q", "ctrl+c"):
            self.running = False
        elif key == "?":
            self.help_visible = True
        elif key == "space":
            self.playing = not self.playing
            self.message = "playing" if self.playing else "paused"
        elif key == "esc":
            if self.grabbed:
                self.grabbed = False
                self.message = "dropped"
            else:
                self.selected = None
        elif key == "c":
            self._add_item("circle")
        elif key == "b":
            self._add_item("box")
        elif key == "t":
            self.prompt = Prompt("text", "text")
        elif key == "tab":
            self._select_next(1)
        elif key == "shift+tab":
            self._select_next(-1)
        elif key == "g":
            self._toggle_grab()
        elif key in ("+", "="):
            self._edit_resize(1)
        elif key in ("-", "_"):
            self._edit_resize(-1)
        elif key == "]":
            self._edit_color(1)
        elif key == "[":
            self._edit_color(-1)
        elif key == "k":
            self._add_keyframe()
        elif key == "x":
            self._remove_keyframe()
        elif key == "n":
            self._jump_keyframe(1)
        elif key == "p":
            self._jump_keyframe(-1)
        elif key == "d":
            self._delete_item()
        elif key == "D":
            self._duplicate_item()
        elif key == "r":
            self._rename_item()
        elif key == "u":
            self._undo_edit()
        elif key == "U":
            self._redo_edit()
        elif key == "o":
            self.onion = not self.onion
            self.message = f"onion skin {'on' if self.onion else 'off'}"
        elif key == "v":
            self._cycle_speed()
        elif key == "e":
            self._cycle_easing()
        elif key == ",":
            self._scrub(-SCRUB_STEP)
        elif key == ".":
            self._scrub(SCRUB_STEP)
        elif key in ("0", "home"):
            self.playhead = 0.0
        elif key == "end":
            self.playhead = self.project.duration
        elif key == "<":
            self._set_duration(self.project.duration - 0.5)
        elif key == ">":
            self._set_duration(self.project.duration + 0.5)
        elif key == "s":
            self._save()
        elif key == "S":
            self.prompt = Prompt("save", "save to", f"{self.project.name}.json")
        elif key == "w":
            self.prompt = Prompt("export", "export to", f"{self.project.name}.py")

    def _prompt_key(self, key: str) -> None:
        prompt = self.prompt
        assert prompt is not None
        if key == "esc":
            self.prompt = None
            self.message = "cancelled"
        elif key == "enter":
            self.prompt = None
            self._commit_prompt(prompt.kind, prompt.buffer.strip())
        elif key == "backspace":
            prompt.buffer = prompt.buffer[:-1]
        elif key == "space":
            prompt.buffer += " "
        elif len(key) == 1:
            prompt.buffer += key

    def _commit_prompt(self, kind: str, value: str) -> None:
        if not value:
            self.message = "cancelled"
            return
        if kind == "text":
            self._add_item("text", text=value)
        elif kind == "rename":
            item = self.selected_item
            if item is None:
                self.message = "nothing selected"
                return
            self._checkpoint()
            old = item.name
            item.name = value
            self.message = f"renamed {old} to {value}"
        elif kind == "save":
            self.path = Path(value).expanduser()
            self._save()
        elif kind == "export":
            try:
                write_script(self.project, Path(value).expanduser())
            except OSError as error:
                self.message = f"export failed: {error}"
            else:
                self.message = f"exported {value} (python {value})"

    # ---------------------------------------------------------------- history

    def _checkpoint(self) -> None:
        """Snapshot the project before a mutation; a new edit clears redo."""
        self._undo.append(self.project.to_dict())
        if len(self._undo) > UNDO_LIMIT:
            del self._undo[0]
        self._redo.clear()

    def _restore(self, data: dict[str, object]) -> None:
        self.project = Project.from_dict(data)
        if self.selected is not None and self.selected >= len(self.project.items):
            self.selected = None
        self.grabbed = False
        self.playhead = clamp(self.playhead, 0.0, self.project.duration)

    def _undo_edit(self) -> None:
        if not self._undo:
            self.message = "nothing to undo"
            return
        self._redo.append(self.project.to_dict())
        self._restore(self._undo.pop())
        self.message = f"undo ({len(self._undo)} left)"

    def _redo_edit(self) -> None:
        if not self._redo:
            self.message = "nothing to redo"
            return
        self._undo.append(self.project.to_dict())
        self._restore(self._redo.pop())
        self.message = "redo"

    # ------------------------------------------------------------- edit verbs

    def _move(self, dx: int, dy: int) -> None:
        self.cursor_x = int(clamp(self.cursor_x + dx, 0, self.canvas.pixel_width - 1))
        self.cursor_y = int(clamp(self.cursor_y + dy, 0, self.canvas.pixel_height - 1))
        if self.grabbed:
            self._edit(self._place_at_cursor, record=False)

    def _place_at_cursor(self, state: ItemState) -> ItemState:
        state.x = float(self.cursor_x)
        state.y = float(self.cursor_y)
        return state

    def _edit(
        self, mutate: Callable[[ItemState], ItemState], *, record: bool = True
    ) -> None:
        """Auto-key: apply ``mutate`` to the sampled state, write it back.

        ``record=False`` skips the undo snapshot; grab-drags checkpoint once
        when the grab starts so a whole drag undoes as one step.
        """
        item = self.selected_item
        if item is None:
            self.message = "select an item first (tab)"
            return
        if record:
            self._checkpoint()
        item.write_state(self._key_time(), mutate(item.sample(self.playhead)))

    def _edit_resize(self, delta: int) -> None:
        def mutate(state: ItemState) -> ItemState:
            state.size = max(1.0, state.size + delta)
            return state

        self._edit(mutate)

    def _edit_color(self, step: int) -> None:
        def mutate(state: ItemState) -> ItemState:
            current = color_to_hex(state.color)
            index = PALETTE.index(current) if current in PALETTE else -step
            state.color = Color.from_hex(PALETTE[(index + step) % len(PALETTE)])
            return state

        self._edit(mutate)

    def _add_item(self, kind: str, text: str = "") -> None:
        self._checkpoint()
        self._counter += 1
        name = f"{kind}{self._counter}"
        color = PALETTE[(self._counter - 1) % len(PALETTE)]
        item = Item(kind=kind, name=name, text=text)
        item.keyframes.append(
            Keyframe(
                time=self._key_time(),
                x=float(self.cursor_x),
                y=float(self.cursor_y),
                size=4.0 if kind == "circle" else 5.0,
                color=color,
            )
        )
        self.project.items.append(item)
        self.selected = len(self.project.items) - 1
        self.grabbed = False
        self.message = f"added {name}"

    def _select_next(self, step: int) -> None:
        count = len(self.project.items)
        if count == 0:
            self.message = "no items yet (c/b/t adds one)"
            return
        if self.selected is None:
            self.selected = 0 if step > 0 else count - 1
        else:
            self.selected = (self.selected + step) % count
        self.grabbed = False
        self._snap_cursor_to_selection()
        item = self.selected_item
        assert item is not None
        self.message = f"selected {item.name}"

    def _snap_cursor_to_selection(self) -> None:
        item = self.selected_item
        if item is None or not item.keyframes:
            return
        state = item.sample(self.playhead)
        self.cursor_x = int(clamp(round(state.x), 0, self.canvas.pixel_width - 1))
        self.cursor_y = int(clamp(round(state.y), 0, self.canvas.pixel_height - 1))

    def _toggle_grab(self) -> None:
        if self.selected_item is None:
            self.message = "select an item first (tab)"
            return
        self.grabbed = not self.grabbed
        if self.grabbed:
            self._checkpoint()
            self._snap_cursor_to_selection()
            self.message = "grabbed: arrows drag, g/esc drops"
        else:
            self.message = "dropped"

    def _add_keyframe(self) -> None:
        item = self.selected_item
        if item is None:
            self.message = "select an item first (tab)"
            return
        self._checkpoint()
        item.write_state(self._key_time(), item.sample(self.playhead))
        self.message = (
            f"keyframe @ {self._key_time():.1f}s ({len(item.keyframes)} total)"
        )

    def _remove_keyframe(self) -> None:
        item = self.selected_item
        if item is None:
            self.message = "select an item first (tab)"
            return
        if item.keyframe_at(self._key_time()) is None or len(item.keyframes) <= 1:
            self.message = "no keyframe here (the last one stays)"
            return
        self._checkpoint()
        item.remove_keyframe(self._key_time())
        self.message = f"removed keyframe @ {self._key_time():.1f}s"

    def _delete_item(self) -> None:
        item = self.selected_item
        if item is None:
            self.message = "select an item first (tab)"
            return
        self._checkpoint()
        self.project.items.remove(item)
        self.selected = None
        self.grabbed = False
        self.message = f"deleted {item.name}"

    def _cycle_easing(self) -> None:
        item = self.selected_item
        if item is None:
            self.message = "select an item first (tab)"
            return
        target = next(
            (kf for kf in item.keyframes if kf.time > self.playhead + TIME_EPSILON),
            item.keyframes[-1],
        )
        if target is item.keyframes[0]:
            self.message = "easing shapes a segment: add a later keyframe first"
            return
        self._checkpoint()
        index = (
            EASING_NAMES.index(target.easing) if target.easing in EASING_NAMES else 0
        )
        target.easing = EASING_NAMES[(index + 1) % len(EASING_NAMES)]
        self.message = f"{target.easing} into t={target.time:.1f}s"

    def _scrub(self, delta: float) -> None:
        self.playing = False
        time = round((self.playhead + delta) * 10.0) / 10.0
        self.playhead = clamp(time, 0.0, self.project.duration)

    def _set_duration(self, duration: float) -> None:
        duration = max(0.5, round(duration * 2.0) / 2.0)
        if duration != self.project.duration:
            self._checkpoint()
        self.project.duration = duration
        self.playhead = clamp(self.playhead, 0.0, self.project.duration)
        self.message = f"duration {self.project.duration:.1f}s"

    def _duplicate_item(self) -> None:
        item = self.selected_item
        if item is None:
            self.message = "select an item first (tab)"
            return
        self._checkpoint()
        self._counter += 1
        copy = Item(kind=item.kind, name=f"{item.kind}{self._counter}", text=item.text)
        for kf in item.keyframes:
            copy.keyframes.append(
                Keyframe(
                    time=kf.time,
                    x=clamp(kf.x + 4.0, 0.0, float(self.canvas.pixel_width - 1)),
                    y=clamp(kf.y + 4.0, 0.0, float(self.canvas.pixel_height - 1)),
                    size=kf.size,
                    color=kf.color,
                    easing=kf.easing,
                )
            )
        self.project.items.append(copy)
        self.selected = len(self.project.items) - 1
        self.grabbed = False
        self._snap_cursor_to_selection()
        self.message = f"duplicated {item.name} as {copy.name}"

    def _rename_item(self) -> None:
        item = self.selected_item
        if item is None:
            self.message = "select an item first (tab)"
            return
        self.prompt = Prompt("rename", "rename to", item.name)

    def _jump_keyframe(self, step: int) -> None:
        item = self.selected_item
        if item is not None:
            times = [kf.time for kf in item.keyframes]
        else:
            times = sorted(
                {kf.time for it in self.project.items for kf in it.keyframes}
            )
        if not times:
            self.message = "no keyframes yet"
            return
        if step > 0:
            target = next((t for t in times if t > self.playhead + TIME_EPSILON), None)
        else:
            target = next(
                (t for t in reversed(times) if t < self.playhead - TIME_EPSILON), None
            )
        if target is None:
            self.message = "no keyframe that way"
            return
        self.playing = False
        self.playhead = clamp(target, 0.0, self.project.duration)
        self.message = f"keyframe @ {self.playhead:.1f}s"

    def _cycle_speed(self) -> None:
        index = SPEEDS.index(self.speed) if self.speed in SPEEDS else SPEEDS.index(1.0)
        self.speed = SPEEDS[(index + 1) % len(SPEEDS)]
        self.message = f"speed x{self.speed:g}"

    def _save(self) -> None:
        if self.path is None:
            self.prompt = Prompt("save", "save to", f"{self.project.name}.json")
            return
        try:
            self.project.save(self.path)
        except OSError as error:
            self.message = f"save failed: {error}"
        else:
            self.message = f"saved {self.path.name}"

    # ---------------------------------------------------------------- runtime

    def tick(self, dt: float) -> None:
        """Advance playback time by ``dt`` seconds when playing."""
        if self.playing and self.prompt is None:
            self.playhead += dt * self.speed
            if self.playhead > self.project.duration:
                self.playhead %= self.project.duration

    # -------------------------------------------------------------- rendering

    def render(self) -> Surface:
        """Draw the whole UI (stage, ruler, status, hints) to a fresh surface."""
        surface = Surface(self.width, self.height)
        self.canvas.clear()
        self._draw_onion_skins()
        draw_items(self.project, self.playhead, self.canvas)
        self._draw_selection_marker()
        self._draw_cursor()
        surface.blit(self.canvas.compose(), 0, 0)
        overlay_text_items(self.project, self.playhead, surface, self.canvas)
        self._draw_ruler(surface, self.project.rows)
        self._draw_status(surface, self.project.rows + 1)
        self._draw_hints(surface, self.project.rows + 2)
        if self.help_visible:
            self._draw_help(surface)
        return surface

    def _draw_onion_skins(self) -> None:
        """Ghost the selected item's other keyframes as dim outlines."""
        item = self.selected_item
        if not self.onion or item is None or item.kind == "text":
            return
        for kf in item.keyframes:
            if abs(kf.time - self.playhead) < TIME_EPSILON:
                continue
            x, y, size = round(kf.x), round(kf.y), max(1, round(kf.size))
            if item.kind == "circle":
                self.canvas.draw_circle(x, y, size, _GHOST, fill=False)
            else:
                self.canvas.draw_rect(
                    x - size, y - size, 2 * size, 2 * size, _GHOST, fill=False
                )

    def _draw_cursor(self) -> None:
        x, y = self.cursor_x, self.cursor_y
        for dx, dy in ((0, 0), (-2, 0), (2, 0), (0, -2), (0, 2)):
            self.canvas.set_pixel(x + dx, y + dy, _WHITE)

    def _draw_selection_marker(self) -> None:
        item = self.selected_item
        if item is None or not item.keyframes:
            return
        state = item.sample(self.playhead)
        if item.kind == "text":
            half_x, half_y = len(item.text) + 1, 3
        else:
            half_x = half_y = round(state.size) + 2
        x, y = round(state.x), round(state.y)
        self.canvas.draw_rect(
            x - half_x, y - half_y, 2 * half_x + 1, 2 * half_y + 1, _DIM
        )

    def _timeline_column(self, time: float) -> int:
        span = max(self.project.duration, TIME_EPSILON)
        return int(clamp(round(time / span * (self.width - 1)), 0, self.width - 1))

    def _draw_ruler(self, surface: Surface, y: int) -> None:
        draw_text(surface, 0, y, "├" + "─" * (self.width - 2) + "┤", _DIM)
        item = self.selected_item
        if item is not None:
            for kf in item.keyframes:
                surface.set_char(self._timeline_column(kf.time), y, "◆", _ACCENT)
        surface.set_char(self._timeline_column(self.playhead), y, "●", _WHITE)

    def _draw_status(self, surface: Surface, y: int) -> None:
        if self.prompt is not None:
            line = f" {self.prompt.label}: {self.prompt.buffer}█"
            draw_text(surface, 0, y, line[: self.width], _WHITE)
            return
        mode = "PLAY" if self.playing else ("GRAB" if self.grabbed else "EDIT")
        clock = f"{mode} {self.playhead:.2f}/{self.project.duration:.2f}s"
        if self.speed != 1.0:
            clock += f" x{self.speed:g}"
        if self.onion:
            clock += " onion"
        parts = [clock]
        item = self.selected_item
        if item is not None and item.keyframes:
            state = item.sample(self.playhead)
            parts.append(
                f"{item.name} ({state.x:.0f},{state.y:.0f}) s={state.size:.0f}"
                f" {color_to_hex(state.color)} kf={len(item.keyframes)}"
            )
        parts.append(self.message)
        draw_text(surface, 0, y, " " + "  ·  ".join(parts)[: self.width - 1], _CHROME)

    def _draw_hints(self, surface: Surface, y: int) -> None:
        hints = (
            " c/b/t add · tab select · g grab · k key · e ease · u undo"
            " · space play · s save · w export · ? help · q quit"
        )
        draw_text(surface, 0, y, hints[: self.width], _DIM)

    def _draw_help(self, surface: Surface) -> None:
        width = max(len(line) for line in _HELP_LINES) + 4
        height = len(_HELP_LINES) + 2
        left = max(0, (self.width - width) // 2)
        top = max(0, (self.height - height) // 2)
        for row in range(height):
            for col in range(width):
                surface.set_char(left + col, top + row, " ", _CHROME, _HELP_BG)
        draw_text(surface, left, top, "┌" + "─" * (width - 2) + "┐", _DIM, _HELP_BG)
        bottom_row = "└" + "─" * (width - 2) + "┘"
        draw_text(surface, left, top + height - 1, bottom_row, _DIM, _HELP_BG)
        for index, line in enumerate(_HELP_LINES):
            row = top + 1 + index
            surface.set_char(left, row, "│", _DIM, _HELP_BG)
            surface.set_char(left + width - 1, row, "│", _DIM, _HELP_BG)
            fg = _WHITE if index == 0 else _CHROME
            draw_text(surface, left + 2, row, line, fg, _HELP_BG)

    # ------------------------------------------------------------------- loop

    def run(
        self, in_stream: TextIO | None = None, out_stream: TextIO | None = None
    ) -> None:
        """Drive the editor against a real terminal until the user quits."""
        out: TextIO = sys.stdout if out_stream is None else out_stream
        renderer = TerminalRenderer(self.width, self.height, out)
        frame = 1.0 / 30.0
        with RawTerminal(in_stream) as keys, renderer:
            last = _time.perf_counter()
            while self.running:
                for key in keys.read_keys(timeout=frame):
                    self.handle_key(key)
                now = _time.perf_counter()
                self.tick(min(now - last, 0.1))
                last = now
                renderer.present(self.render())


__all__ = ["BuilderApp", "Prompt"]
