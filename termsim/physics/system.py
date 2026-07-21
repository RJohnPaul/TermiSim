"""The physics system: the per-step pipeline tying the subsystem together.

Pipeline order (deterministic):

1. **Integrate** — apply gravity, accumulated forces, and damping, then advance
   positions with semi-implicit (symplectic) Euler.
2. **Broad phase** — bucket collider AABBs into a spatial hash to get candidate
   pairs cheaply.
3. **Narrow phase** — turn overlapping, layer-compatible pairs into contacts and
   emit collision/trigger events.
4. **Resolve** — iterate velocity impulses, then correct positions.
5. **Sleep** — let slow bodies go to sleep so idle scenes cost almost nothing.

Constructed with an explicit :class:`PhysicsConfig` (dependency injection); it is
an object-style system added to a world's scheduler.
"""

from __future__ import annotations

from termsim.collisions import (
    BoxCollider,
    CircleCollider,
    ColliderBase,
    Contact,
    detect,
    layers_interact,
)
from termsim.ecs import Entity, World
from termsim.events import CollisionEvent, TriggerEvent
from termsim.math import Transform
from termsim.utils import SpatialHash

from .body import BodyKind, RigidBody
from .config import PhysicsConfig
from .solver import correct_position, resolve_velocity

#: Speed^2 above which a body counts as "moving" for wake purposes.
_MOVE_EPSILON = 1e-4

_ColliderItem = tuple[ColliderBase, Transform]


class PhysicsSystem:
    """Advances rigid-body physics for a world by one fixed step."""

    __slots__ = ("config",)

    def __init__(self, config: PhysicsConfig | None = None) -> None:
        self.config = config if config is not None else PhysicsConfig()

    def update(self, world: World, dt: float) -> None:
        """Run the full physics step (intended as a scheduler system)."""
        self._integrate(world, dt)
        items, pairs = self._broadphase(world)
        solids = self._narrowphase(world, items, pairs)
        self._resolve(world, solids)
        if self.config.allow_sleeping:
            self._update_sleep(world, dt)

    # -- integration --------------------------------------------------------

    def _integrate(self, world: World, dt: float) -> None:
        gravity = self.config.gravity
        for _eid, (transform, body) in world.query(Transform, RigidBody):
            if not body.is_movable or body.sleeping:
                continue
            if body.kind is BodyKind.DYNAMIC:
                body.velocity.add_scaled_(gravity, body.gravity_scale * dt)
                body.velocity.add_scaled_(body.force, body.inverse_mass * dt)
                if body.linear_damping > 0.0:
                    body.velocity.scale_(max(0.0, 1.0 - body.linear_damping * dt))
            transform.position.add_scaled_(body.velocity, dt)
            transform.rotation += body.angular_velocity * dt
            body.force.set(0.0, 0.0)

    # -- broad phase --------------------------------------------------------

    def _broadphase(
        self, world: World
    ) -> tuple[dict[Entity, _ColliderItem], list[tuple[Entity, Entity]]]:
        grid: SpatialHash[Entity] = SpatialHash(self.config.broadphase_cell_size)
        items: dict[Entity, _ColliderItem] = {}
        for entity, (transform, circle) in world.query(Transform, CircleCollider):
            items[entity] = (circle, transform)
            grid.insert(entity, circle.aabb(transform))
        for entity, (transform, box) in world.query(Transform, BoxCollider):
            items[entity] = (box, transform)
            grid.insert(entity, box.aabb(transform))
        return items, grid.candidate_pairs()

    # -- narrow phase + events ---------------------------------------------

    def _narrowphase(
        self,
        world: World,
        items: dict[Entity, _ColliderItem],
        pairs: list[tuple[Entity, Entity]],
    ) -> list[Contact]:
        solids: list[Contact] = []
        for a, b in pairs:
            col_a, ta = items[a]
            col_b, tb = items[b]
            if not layers_interact(col_a, col_b):
                continue
            contact = detect(a, col_a, ta, b, col_b, tb)
            if contact is None:
                continue
            if contact.sensor:
                if col_a.is_sensor:
                    world.events.emit(TriggerEvent(a, b))
                if col_b.is_sensor:
                    world.events.emit(TriggerEvent(b, a))
            else:
                world.events.emit(CollisionEvent(a, b))
                solids.append(contact)
        return solids

    # -- resolution ---------------------------------------------------------

    def _resolve(self, world: World, solids: list[Contact]) -> None:
        active: list[Contact] = []
        for contact in solids:
            body_a = world.try_get(contact.a, RigidBody)
            body_b = world.try_get(contact.b, RigidBody)
            a_awake = self._is_awake_dynamic(body_a)
            b_awake = self._is_awake_dynamic(body_b)
            a_moving = a_awake and body_a.velocity.length_squared() > _MOVE_EPSILON  # type: ignore[union-attr]
            b_moving = b_awake and body_b.velocity.length_squared() > _MOVE_EPSILON  # type: ignore[union-attr]
            if body_a is not None and body_a.sleeping and b_moving:
                body_a.wake()
                a_awake = True
            if body_b is not None and body_b.sleeping and a_moving:
                body_b.wake()
                b_awake = True
            if a_awake or b_awake:
                active.append(contact)
        for _ in range(self.config.velocity_iterations):
            for contact in active:
                resolve_velocity(world, contact)
        for contact in active:
            correct_position(world, contact, self.config)

    @staticmethod
    def _is_awake_dynamic(body: RigidBody | None) -> bool:
        return body is not None and body.kind is BodyKind.DYNAMIC and not body.sleeping

    # -- sleeping -----------------------------------------------------------

    def _update_sleep(self, world: World, dt: float) -> None:
        threshold_sq = self.config.sleep_linear_threshold**2
        for _eid, (_transform, body) in world.query(Transform, RigidBody):
            if body.kind is not BodyKind.DYNAMIC or body.sleeping:
                continue
            slow = (
                body.velocity.length_squared() < threshold_sq
                and abs(body.angular_velocity) < self.config.sleep_linear_threshold
            )
            if slow:
                body.sleep_timer += dt
                if body.sleep_timer >= self.config.sleep_time:
                    body.sleeping = True
                    body.velocity.set(0.0, 0.0)
                    body.angular_velocity = 0.0
            else:
                body.sleep_timer = 0.0


__all__ = ["PhysicsSystem"]
