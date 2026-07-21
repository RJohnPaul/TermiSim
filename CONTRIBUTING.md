# Contributing to TermSim

Thanks for your interest. TermSim aims to be foundational infrastructure, so we
hold the bar high on architecture, typing, and tests. This guide explains how to
work in the codebase.

## Development setup

```bash
git clone https://github.com/termsim/termsim
cd termsim
python -m venv .venv && source .venv/bin/activate
python -m pip install -e ".[dev]"
pre-commit install
```

## The checks

Everything CI runs, you can run locally:

```bash
ruff check termsim tests        # lint
ruff format termsim tests       # format
mypy                            # strict type-check
pytest                          # tests
pytest --cov=termsim            # tests with coverage
```

A change is mergeable when all four are green.

## Architecture rules (non-negotiable)

Read [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) first. In particular:

1. **Respect the layer graph.** A module may only import from layers *below* it.
   `math` imports nothing outside the stdlib. No import cycles.
2. **No global state.** Worlds, registries, RNGs, and clocks are objects you pass.
   Never use the global `random` module — use `termsim.math.Rng`.
3. **Composition over inheritance.** Behavior is components + systems, not deep
   class trees.
4. **No magic numbers.** Named constants live in `termsim/math/constants.py` (or a
   subsystem's `constants` module).
5. **File size.** Cap 400 lines, target 150–250. A file outgrowing that is a
   package waiting to be split.
6. **Typing.** Full type hints; `mypy --strict` must pass. Public API uses
   `Protocol`s for extension points.
7. **Determinism.** Anything in the fixed-timestep `step()` path must be
   deterministic: no wall-clock reads, stable iteration order, seeded RNG only.

## Tests

- Every new module ships with tests in `tests/`.
- Physics/solver work needs correctness tests (energy/momentum behavior, known
  analytic cases), marked `@pytest.mark.physics`.
- Performance-sensitive code gets a benchmark in `benchmarks/`.

## Commit style

Conventional Commits (`feat:`, `fix:`, `docs:`, `refactor:`, `test:`, `perf:`,
`chore:`). Keep commits focused and reviewable.

## Pull requests

- One logical change per PR.
- Describe *why*, not just *what*; link related issues.
- Make sure CI is green before requesting review.
