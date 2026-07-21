# The animation builder

`termsim.builder` is an interactive TUI for creating terminal animations
without writing code. It is also a worked example of the engine's layers: the
braille `Canvas` for the stage, the diffing `TerminalRenderer` for flicker-free
redraws, the `animation` easing library for keyframe curves, and the new
raw-mode keyboard input in `termsim.ui`.

```bash
python -m termsim.builder             # start a blank project
python -m termsim.builder anim.json   # open (or create on save) a project
python -m termsim.builder anim.json --play    # replay it, no editor
python -m termsim.builder anim.json --static  # print one frame (works piped)
```

## The editing model

Everything on the stage is an **item** (circle, box, or text) whose position,
size, and color are given entirely by **keyframes** on a shared timeline.
Playback interpolates between keyframes; each keyframe names the easing used
for the segment *into* it.

Editing is **auto-keyed**, like conventional animation tools: moving, resizing,
or recoloring an item writes to the keyframe under the playhead — creating one
there first if needed. The workflow is scrub, tweak, scrub, tweak, then press
`space` and watch it move.

Every edit is **undoable** (`u` / `U`, up to 100 steps); a grab-drag counts as
one step no matter how far you drag. Turn on **onion skinning** (`o`) to see
dim ghost outlines of the selected item's other keyframes while you position
it, and slow playback down (`v`) to inspect an easing frame by frame.

## Keys

| Key | Action |
| --- | --- |
| arrows / shift+arrows | move the cursor (shifted jumps 4 pixels) |
| `c` / `b` / `t` | add a circle / box / text item at the cursor |
| `tab` / `shift+tab` | cycle selection (`esc` deselects) |
| `g` | grab: arrows drag the selected item, auto-keying |
| `+` / `-` | grow / shrink the selected item |
| `[` / `]` | cycle the item through the palette |
| `k` / `x` | add / remove a keyframe at the playhead |
| `n` / `p` | jump the playhead to the next / previous keyframe |
| `e` | cycle the easing into the next keyframe |
| `u` / `U` | undo / redo (a whole grab-drag undoes as one step) |
| `D` | duplicate the selected item (offset copy, keyframes and all) |
| `r` | rename the selected item |
| `o` | toggle onion skinning (ghost outlines of the selection's other keyframes) |
| `space` | play / pause |
| `v` | cycle the playback speed (×0.25 / ×0.5 / ×1 / ×2) |
| `,` / `.` | step the playhead by 0.1 s |
| `0` / `end` | jump to the start / end of the timeline |
| `<` / `>` | shorten / lengthen the animation |
| `d` | delete the selected item |
| `s` / `S` | save / save as (JSON) |
| `w` | export a standalone Python script |
| `?` | help overlay |
| `q` | quit |

The bottom three rows are chrome: a timeline ruler (`◆` keyframes of the
selected item, `●` playhead), a status line, and key hints.

## Saving and exporting

Projects persist as plain JSON (`Project.save` / `Project.load`), so they diff
cleanly in git and are trivially scriptable. `w` exports a **standalone Python
script** that embeds the project and replays it through
`termsim.builder.play` — run it in a terminal to animate, pass `--loop` to
repeat, or `--static` to print a single frame:

```bash
python my_anim.py --loop
```

## Programmatic use

The editor is a thin shell over an importable model, so animations can also be
built or post-processed in code:

```python
from termsim.builder import Item, Keyframe, Project, play

project = Project(name="pulse", cols=60, rows=18, duration=2.0)
dot = Item(kind="circle", name="dot")
dot.set_keyframe(Keyframe(time=0.0, x=20.0, y=36.0, size=2.0, color="#4884ff"))
dot.set_keyframe(
    Keyframe(time=2.0, x=100.0, y=36.0, size=6.0, color="#ff4040", easing="out_bounce")
)
project.items.append(dot)
play(project)
```

Coordinates are in the stage's braille sub-pixel space (2x4 pixels per cell).
`BuilderApp.handle_key`, `tick`, and `render` are pure state transitions, so
the whole editor is headless-testable — see `tests/test_builder.py`.
