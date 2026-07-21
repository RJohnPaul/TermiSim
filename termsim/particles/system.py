"""The particle system: spawning, integration, and recycling.

An object-style system: for every ``Transform`` + ``ParticleEmitter`` it spawns
new particles (rate-based plus any queued burst), integrates the live ones under
gravity and drag, and recycles the dead back into the emitter's pool. All
randomness comes from the world's seeded RNG, so particle effects are
deterministic.
"""

from __future__ import annotations

from termsim.ecs import World
from termsim.math import Rng, Transform, Vector2

from .emitter import ParticleEmitter


class ParticleSystem:
    """Advances all particle emitters in a world by one step."""

    __slots__ = ()

    def update(self, world: World, dt: float) -> None:
        rng = world.rng
        for _entity, (transform, emitter) in world.query(Transform, ParticleEmitter):
            self._spawn(rng, transform, emitter, dt)
            self._integrate(emitter, dt)

    def _spawn(
        self, rng: Rng, transform: Transform, emitter: ParticleEmitter, dt: float
    ) -> None:
        to_spawn = emitter.pending_burst
        emitter.pending_burst = 0
        if emitter.emitting:
            emitter.accumulator += emitter.rate * dt
            whole = int(emitter.accumulator)
            emitter.accumulator -= whole
            to_spawn += whole
        if to_spawn <= 0:
            return
        # Every listed particle is alive at spawn time (the previous step's
        # integrate compacted the dead out), so ``len`` is the live count and
        # we avoid re-scanning the whole list for each particle we spawn.
        capacity = emitter.max_particles - len(emitter.particles)
        if capacity <= 0:
            return
        origin = transform.position + emitter.offset
        for _ in range(min(to_spawn, capacity)):
            self._launch(rng, emitter, origin)

    def _launch(self, rng: Rng, emitter: ParticleEmitter, origin: Vector2) -> None:
        particle = emitter.pool.acquire()
        angle = emitter.direction + rng.uniform(-emitter.spread, emitter.spread) * 0.5
        speed = rng.uniform(*emitter.speed)
        particle.position.copy_from(origin)
        particle.velocity.copy_from(Vector2.from_angle(angle, speed))
        particle.max_life = rng.uniform(*emitter.lifetime)
        particle.life = particle.max_life
        particle.size = emitter.size
        particle.alive = True
        emitter.particles.append(particle)

    def _integrate(self, emitter: ParticleEmitter, dt: float) -> None:
        # Compact survivors in place: dead particles are returned to the pool
        # and the live ones slide down to fill the gaps, so steady-state
        # emission never reallocates the backing list.
        particles = emitter.particles
        gravity = emitter.gravity
        drag = emitter.drag
        write = 0
        for particle in particles:
            if not particle.alive:
                continue
            particle.life -= dt
            if particle.life <= 0.0:
                emitter.pool.release(particle)
                continue
            particle.velocity.add_scaled_(gravity, dt)
            if drag > 0.0:
                particle.velocity.scale_(max(0.0, 1.0 - drag * dt))
            particle.position.add_scaled_(particle.velocity, dt)
            particles[write] = particle
            write += 1
        del particles[write:]


__all__ = ["ParticleSystem"]
