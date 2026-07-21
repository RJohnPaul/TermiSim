# TermSim Architecture

> A real-time **simulation** engine for terminal applications.
> Physics is one subsystem; particles, fluids, animation, lighting, and UI are peers.

This document is the source of truth for *why* TermSim is shaped the way it is.
Every package below has a single responsibility and a strictly enforced
dependency direction. Read this before adding a module.

---

## 1. Why "simulation engine", not "physics engine"

A physics engine answers one question: *how do rigid bodies move?* That ceiling
is too low. The same primitives — a fixed-timestep loop, a world of entities,
spatial queries, a rasterizer — power particle effects, cellular fluids, animated
dashboards, scientific visualizations, and physics-aware UI.

So the bottom of the stack is a **generic simulation substrate** (ECS + a
deterministic clock + an event bus + a renderer), and physics is a *plugin-grade
subsystem* layered on top, exactly like particles or fluids. This is the single
most important decision in the project: it is what lets `termsim` become
infrastructure other frameworks build on, rather than a closed game loop.

Consequences:

- The core has **no concept of "a body"**. It has entities, components, systems.
- Physics, particles, fluids, lighting are all just *(components + systems)*.
- A user who only wants animated UI never imports `termsim.physics`.

---

## 2. Layered dependency graph (strictly acyclic)

Arrows mean "may import". A module may **never** import from a layer above it.
This is enforced in CI (an import-linter contract) and by code review.

```
        ┌───────────────────────────────────────────────┐
 L5 app │  examples/        ui/          plugins/         │
        └───────────────▲───────────────▲────────────────┘
                        │               │
        ┌───────────────┴───────────────┴────────────────┐
 L4 orch│                 engine/                          │  (the only orchestrator)
        └───────────────────────▲─────────────────────────┘
                                │
        ┌───────────────────────┴─────────────────────────┐
 L3 sub │ physics/ particles/ fluids/ animation/ lighting/ │  (simulation subsystems)
        │ camera/ scene/ constraints/ collisions/          │
        └───────────────────────▲─────────────────────────┘
                                │
        ┌───────────────────────┴─────────────────────────┐
 L2 core│  ecs/        renderer/        events/      time/ │  (the substrate)
        └───────────────────────▲─────────────────────────┘
                                │
        ┌───────────────────────┴─────────────────────────┐
 L1 found│  math/        geometry/        utils/            │  (zero-dependency)
        └──────────────────────────────────────────────────┘
```

- **L1 `math`** depends on the Python standard library only. Nothing else in the
  project may have a hard runtime dependency outside stdlib either — the core is
  **zero-dependency** on purpose. That is a feature: `pip install termsim` pulls
  nothing.
- **L2 core** is the substrate every subsystem speaks: an ECS world, a renderer
  surface, an event bus, and a deterministic clock.
- **L3 subsystems** are independent of each other wherever possible. `particles`
  does not import `physics`. They communicate through components and events, not
  direct calls.
- **L4 `engine`** is the *only* place allowed to wire subsystems together into a
  running loop. It is an orchestrator, not a god object.
- **L5** is application-facing: ready-made UI widgets, third-party plugins,
  and runnable examples.

---

## 3. ECS as the backbone (composition over inheritance)

Entities are integer ids. Components are plain data (slotted dataclasses).
Systems are stateless-ish functions over component queries. The `World` owns
component storage, global `Resources`, the `EventBus`, and the system scheduler.

```python
eid = world.spawn(Transform(...), RigidBody(...), Sprite(...))
for eid, (tf, body) in world.query(Transform, RigidBody):
    ...
```

Why ECS instead of a `GameObject` class tree:

- **Modularity** — a "bouncing ball" is `Transform + RigidBody + CircleCollider +
  Sprite`. A "smoke puff" is `Transform + Particle + Sprite`. New behavior =
  new component + new system, never a deeper inheritance chain.
- **Data-oriented performance** — components of one type live together, which is
  cache-friendlier and lets us batch and (later) vectorize hot loops.
- **Extensibility** — plugins add components and systems without touching core.

We deliberately keep a thin **scene-graph** layer (`scene/`) *on top of* the ECS
for hierarchical transforms (parent/child), because trees are the natural model
for cameras, UI, and grouped animation — but the scene graph compiles down to
ECS components; it is not a parallel object model.

---

## 4. Determinism: fixed timestep, decoupled render

The simulation advances in **fixed `dt` steps** (default `1/120 s`) using the
classic accumulator pattern; rendering runs as fast as the terminal allows and
**interpolates** between the last two simulation states.

```
accumulator += frame_time
while accumulator >= dt:
    world.step(dt)        # deterministic
    accumulator -= dt
alpha = accumulator / dt
renderer.draw(world, alpha)   # interpolated, non-authoritative
```

Determinism requirements, all enforced by design:

1. **Fixed `dt`** — physics never sees wall-clock jitter.
2. **Seeded RNG per world** (`termsim.math.rng.Rng`) — *no* use of the global
   `random` module anywhere in the engine. RNG state is explicit and forkable.
3. **Stable iteration order** — component storage preserves insertion order;
   systems run in a declared, fixed order.
4. **No wall-clock reads in `step()`** — the clock is injected, so tests can
   drive it.

Determinism is what makes physics tests, regression tests, and reproducible
scientific simulations possible.

---

## 5. Rendering: surface, backends, capability detection

The renderer is **decoupled** from the simulation. Subsystems do not draw to the
screen; they emit drawing intent (sprites, lines, fills, points) which the
renderer rasterizes onto a `Surface` of cells, then diffs against the previous
frame and emits the minimal escape sequences.

Resolution is chosen automatically by querying terminal capabilities and picking
the densest backend that the terminal supports:

| Backend      | Sub-cell resolution | Notes                                  |
|--------------|---------------------|----------------------------------------|
| `ascii`      | 1×1                 | universal fallback                     |
| `half_block` | 1×2 (▀ ▄ + bg/fg)   | doubles vertical resolution, full color|
| `quadrant`   | 2×2 (▘▝▖▗▚▞ …)       | 4× density                             |
| `braille`    | 2×4 (⠁⠂…⣿)          | 8× density, monochrome-ish per cell    |

Pipeline guarantees:

- **Double buffering** — write to a back buffer, swap on `flush()`.
- **Dirty-cell diffing** — only changed cells are written to the terminal.
- **Frame scheduler with adaptive refresh** — targets a configurable FPS
  (default 120) and degrades gracefully under load instead of falling behind.

> Honest note on performance: in pure CPython the realistic ceiling for a busy
> scene is well below 120 FPS. The architecture is built so the *hot kernels*
> (broad-phase, integration, rasterization) sit behind narrow interfaces and can
> later be backed by a native (Rust/C) acceleration module **without any API
> change**. The pure-Python path is always the reference implementation and the
> correctness oracle.

---

## 6. Events, plugins, and no global state

- **Events** — a typed `EventBus` (publish/subscribe) carries input (mouse,
  keyboard, resize), collision/physics/animation/timer/lifecycle, and plugin
  events. Subsystems stay decoupled by talking through it.
- **Plugins** — discovered via `importlib.metadata` entry points
  (`termsim.plugins`), so `pip install termsim-fire` is enough. A plugin gets a
  `Registry` and can register components, systems, render backends, particle
  presets, and event handlers. Nothing in core hard-codes a plugin.
- **No global state / dependency injection** — there are no module-level
  singletons. The `World`, `Registry`, `Rng`, and clock are objects you create
  and pass. This is what makes multiple independent simulations in one process,
  and deterministic tests, possible.

---

## 7. Performance strategy (designed in, measured continuously)

- Slotted dataclasses (`__slots__`) for every hot type — no per-instance dict.
- **Object pools** for short-lived entities (particles, contacts).
- **Spatial partitioning** (uniform spatial hash + quadtree) for broad-phase.
- **Dirty-rectangle / dirty-cell** rendering so static scenes cost ~nothing.
- Caching of derived data (world matrices, AABBs) with explicit invalidation.
- A `benchmarks/` suite tracks regressions; perf is a tested property, not a hope.

---

## 8. Code quality contract

Strict typing (PEP 604 unions, `Protocol`s for extension points), SOLID,
composition over inheritance, dependency injection, no magic numbers (see
`termsim/math/constants.py`), no hidden globals, PEP 8, `ruff` + `mypy` in CI.
Files cap at **400 lines** (target 150–250); a file that grows past that is a
package that hasn't been split yet.

---

## 9. Build order (phases)

1. **Architecture** (this document).
2. **Project structure** — packages, tooling, CI, license.
3. **`math`** — vectors, matrix, transform, interpolation, curves, spring, noise,
   AABB, deterministic RNG. *(foundational; everything depends on it)*
4. **`renderer`** — surface, backends, diffing, scheduler.
5. **`ecs` + `events` + `time`** — the substrate.
6. **`physics`** + `collisions` + `constraints`.
7. **`animation`**, **`particles`**, **`camera`**, **`scene`**.
8. **`fluids`**, **`lighting`**.
9. **`ui`**, **`plugins`**, **`examples`**, docs site, benchmarks.

Each phase ships with tests and is "green" before the next begins.
