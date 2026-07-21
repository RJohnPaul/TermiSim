"""TermSim — a real-time simulation engine for terminal applications.

TermSim is a *simulation* substrate, not merely a physics library: a generic
core (ECS + deterministic clock + event bus + renderer) on top of which physics,
particles, fluids, animation, and lighting are independent, composable
subsystems.

See ``docs/ARCHITECTURE.md`` for the layering and design rationale.

Implemented subsystems: ``math``, ``renderer``, ``ecs``, ``events``, ``time``,
``physics``, ``collisions``, ``constraints``, ``camera``, ``engine``,
``animation``, ``particles``, ``scene``, ``fluids``, ``lighting``, ``ui``,
``plugins``, and ``utils``. Import only what you need — the core is
zero-dependency. ``builder`` sits on top of them all: an interactive terminal
animation editor (``python -m termsim.builder``).
"""

from __future__ import annotations

__version__ = "0.0.1"
__all__ = ["__version__"]
