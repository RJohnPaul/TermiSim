"""Engine orchestrator (Layer 4).

The only layer permitted to wire subsystems into a running loop. Provides the
:class:`Engine` (time + simulation + rendering), the :class:`Visual` component,
and the :func:`render_world` bridge from the ECS to the renderer.

    engine = Engine(cols=80, rows=24)
    engine.add_system(PhysicsSystem())
    engine.world.spawn(Transform(...), RigidBody.dynamic(), Visual(...))
    engine.run(duration=10)
"""

from __future__ import annotations

from .engine import Engine
from .render import render_world, world_bounds_center
from .visual import Visual, VisualKind

__all__ = [
    "Engine",
    "Visual",
    "VisualKind",
    "render_world",
    "world_bounds_center",
]
