# TermSim

A real-time **simulation** engine for terminal applications — physics, particles,
fluids, animation, and lighting, built on a shared ECS substrate and a sub-cell
rasterizer.

TermSim is the engine other terminal frameworks build on. It is not a game and
not a TUI toolkit; it is the layer underneath both.

## Status

Pre-alpha. The zero-dependency `math` foundation is implemented, typed, and
tested. The renderer, ECS, and physics subsystems are being built phase by phase
— see the [roadmap in the README](https://github.com/termsim/termsim#roadmap).

## Why a simulation engine?

A physics engine only moves rigid bodies. The same primitives — a fixed-timestep
loop, an entity world, spatial queries, a rasterizer — drive particle effects,
cellular fluids, animated dashboards, scientific visualizations, weather, and
physics-aware UI. So the core is a generic simulation substrate and physics is
one subsystem among peers.

Read the [Architecture](ARCHITECTURE.md) for the full design.

## Install

```bash
pip install termsim          # zero dependencies
```

## A taste

```python
from termsim.math import Vector2, Rng, fbm

pos = Vector2(3.0, 4.0)
vel = Vector2.from_angle(0.5) * 12.0
pos.add_scaled_(vel, 0.016)        # allocation-free integration step

rng = Rng(seed=42)                 # deterministic; no global state
print(rng.unit_vector2(), fbm(0.3, 0.7, octaves=4))
```
