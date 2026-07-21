<h1 align="center">TermSim</h1>

<p align="center">
  <img src="Intro.png" alt="TermSim" width="100%">
</p>

<p align="center">
  <strong>A real-time simulation engine for terminal applications.</strong>
</p>

<p align="center">
  <em>Physics, particles, fluids, animation, lighting — and an interactive animation editor — for the terminal.</em>
</p>

<p align="center">
  <a href="https://github.com/termsim/termsim/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/termsim/termsim/actions/workflows/ci.yml/badge.svg"></a>
  <img alt="Python" src="https://img.shields.io/badge/python-3.11%20%7C%203.12%20%7C%203.13-blue">
  <img alt="Dependencies" src="https://img.shields.io/badge/dependencies-zero-brightgreen">
  <a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-green"></a>
  <img alt="Typed" src="https://img.shields.io/badge/mypy-strict-blue">
</p>

---

TermSim is the simulation substrate other terminal frameworks build on. It is
**not** a game, and **not** a TUI toolkit — it is the engine underneath both.
Think Box2D + Matter.js + Framer Motion + a sub-cell rasterizer, designed from
the ground up for the constraints of a character grid.

> **Status: alpha.** All core subsystems are implemented and tested — math,
> renderer (with sub-cell backends), ECS, events, time, physics, collisions,
> constraints, camera, the engine orchestrator, animation, particles, scene
> graph, fluids, lighting, UI, plugins, and the interactive animation builder.
> See [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) and the
> [roadmap](#roadmap).

## Why a *simulation* engine?

A physics engine only moves rigid bodies. The same primitives — a fixed-timestep
loop, an entity world, spatial queries, a rasterizer — also drive particle
effects, cellular fluids, animated dashboards, scientific visualizations,
educational tools, weather, and physics-aware UI. So TermSim's core is a generic
simulation substrate (ECS + deterministic clock + event bus + renderer), and
physics is just one subsystem layered on top, exactly like particles or fluids.

That is the whole bet: a *simulation* engine can become foundational
infrastructure; a "terminal physics" library cannot.

## Highlights

- **Zero-dependency core.** `pip install termsim` pulls nothing but the stdlib.
- **Deterministic.** Fixed timestep, seeded per-world RNG, stable iteration —
  reproducible simulations and testable physics.
- **Sub-cell rendering.** Auto-selects ASCII → half-block → quadrant → braille
  for up to 8× the apparent resolution, with double-buffered dirty-cell diffing.
- **Composition over inheritance.** ECS everywhere; behavior is data + systems.
- **No global state.** Worlds, registries, and RNGs are objects you create and
  pass. Run many independent simulations in one process.
- **Extensible by design.** Plugins (`pip install termsim-fire`) register
  components, systems, render backends, and presets via entry points.
- **An interactive animation editor** ships in the box — keyframe animations
  in your terminal without writing code, then export them as Python scripts.

## Installation

TermSim is not on PyPI yet. Install from source:

```bash
git clone https://github.com/termsim/termsim.git
cd termsim
python -m pip install -e .          # engine only (zero dependencies)
python -m pip install -e ".[dev]"   # + test/lint/type tooling
```

Requires Python 3.11+. No compiler, no native wheels, no dependencies.

## Quick start

```python
from termsim.math import Vector2, Rng, fbm

pos = Vector2(3.0, 4.0)
vel = Vector2(1.0, 0.0).rotated(0.5)      # rotate 0.5 rad
pos += vel * 0.016                         # integrate one frame
print(pos, pos.length())

rng = Rng(seed=42)                         # deterministic, no globals
print(rng.uniform(0, 10), rng.unit_vector2())

height = fbm(0.3, 0.7, octaves=4)          # fractal noise for terrain/clouds
```

## The animation editor

You don't have to write code to make an animation — build one interactively:

```bash
python -m termsim.builder my_anim.json
```

```text
                            termsim
                                        ⡏⠉⣉⣩⣉⡉⠉⡇
                                        ⡇⣸⣿⣿⣿⣿⡀⡇
                                ⠄       ⡇⠸⣿⣿⣿⡿ ⡇
                               ⠁⠅⠁      ⠧⠤⠤⠬⠤⠤⠤⠇


◆───────────────────────────────●──────────────────────────────◆
 EDIT 1.50/3.00s  ·  ball (87,23) s=5 #d4506d kf=3  ·  keyframe
 c/b/t add · tab select · g grab · k key · e ease · u undo · …
```

Place circles, boxes, and text on a sub-pixel braille stage, scrub the
timeline, and keyframe position, size, and color with any of the engine's 22
easings — auto-keyed as you drag, like a real animation tool. The editor has
the features you'd expect from one:

- **Undo / redo** (`u` / `U`) — up to 100 steps; a whole drag undoes as one.
- **Onion skinning** (`o`) — ghost outlines of the selection's other keyframes.
- **Keyframe navigation** (`n` / `p`) — snap the playhead between keyframes.
- **Duplicate & rename** (`D` / `r`) — build scenes out of variations.
- **Variable playback speed** (`v`) — inspect an easing at ×0.25, or skim at ×2.

Press `?` inside for the full key map. Projects save as JSON (they diff cleanly
in git) and export as standalone Python scripts:

```bash
python -m termsim.builder my_anim.json --play   # replay a saved project
python my_anim.py --loop                        # or run an exported script
```

See [`docs/builder.md`](docs/builder.md) for a walkthrough and the programmatic
API — the editor is a thin shell over an importable, headless-testable model.

## Examples

Every script animates live in a real terminal and falls back to a single
composited frame when piped or run with `--static`:

```bash
python examples/fireworks.py         # two-stage rocket→burst particles + screen shake
python examples/galaxy_orbit.py      # stars on softened inverse-square orbits, comet trails
python examples/double_pendulum.py   # RK4 chaotic dynamics with a rainbow tip-trail
python examples/flag_wave.py         # mass-spring cloth rippling in Perlin-noise wind
python examples/bouncing_balls.py    # rigid bodies, collisions, restitution
python examples/particle_fountain.py # pooled particle emitter under gravity
python examples/falling_sand.py      # cellular sand/water automaton
```

Each is self-contained and reads as a tour of one subsystem (particles, central
gravity, integrators, constraints). Run with `PYTHONPATH=.` if `termsim` is not
installed.

## Project layout

```
termsim/
  math/         vectors, matrix, transform, curves, spring, noise, RNG  ✅
  utils/        object pool, spatial hash                               ✅
  renderer/     surface, sub-cell backends, diffing terminal renderer   ✅
  ecs/          entities, components, systems, world, scheduler         ✅
  events/       typed event bus (input, collision, lifecycle, plugin)   ✅
  time/         deterministic clock & fixed-timestep loop               ✅
  physics/      rigid bodies, integration, broad/narrow phase, solver   ✅
  collisions/   colliders, layers, triggers/sensors, detection          ✅
  constraints/  joints, springs, ropes, chains, pendulums               ✅
  camera/       world/screen transforms, follow, zoom, shake            ✅
  engine/       orchestrator + ECS→renderer bridge                      ✅
  animation/    tween/timeline engine & full easing library             ✅
  particles/    pooled emitters & presets (fire, smoke, rain, …)        ✅
  scene/        hierarchical scene graph over the ECS                   ✅
  fluids/       cellular sand/water/smoke automaton                     ✅
  lighting/     light sources, falloff, shadow approximation            ✅
  ui/           physics-aware widgets + raw-mode keyboard input         ✅
  plugins/      plugin registry & entry-point discovery                 ✅
  builder/      interactive terminal animation editor (TUI)             ✅
  geometry/     shapes & geometric queries                              ◻
examples/  tests/  docs/  benchmarks/
```

Dependencies flow strictly downward (`math` depends on nothing); see
[`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md).

## Development

```bash
python -m pip install -e ".[dev]"
pytest                                        # run the test suite
ruff check termsim tests examples benchmarks  # lint
ruff format --check .                         # formatting
mypy                                          # strict type-check
```

CI runs the same gate on Python 3.11–3.13 (see
[`.github/workflows/ci.yml`](.github/workflows/ci.yml)), and
[pre-commit](https://pre-commit.com) hooks are configured in
[`.pre-commit-config.yaml`](.pre-commit-config.yaml).

## Contributing

Contributions are welcome — bug reports, examples, subsystems, plugins, and
docs alike. Start with [`CONTRIBUTING.md`](CONTRIBUTING.md) for the workflow
and code conventions, and [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) for
how the layers fit together. Good first contributions include new examples,
particle/easing presets, and render backends.

## Roadmap

- [x] **Phase 1** — Architecture
- [x] **Phase 2** — Project structure & tooling
- [x] **Phase 3** — `math` (vectors, matrix, transform, curves, spring, noise, RNG)
- [x] **Phase 4** — `renderer` (surface, sub-cell backends, diffing terminal renderer)
- [x] **Phase 5** — `ecs` + `events` + `time`
- [x] **Phase 6** — `physics` + `collisions` + `constraints`
- [x] **Phase 7** — `animation`, `particles`, `camera`, `scene`, `engine`
- [x] **Phase 8** — `fluids`, `lighting`
- [x] **Phase 9** — `ui`, `plugins`, examples
- [x] **Phase 10** — `builder` (interactive animation editor: undo/redo, onion skinning, keyframe tools)
- [ ] **Next** — `geometry` (polygon/GJK), rotational dynamics, native acceleration, docs site, PyPI release

## License

MIT — see [LICENSE](LICENSE).
# TermiSim
