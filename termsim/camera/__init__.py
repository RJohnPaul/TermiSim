"""Camera subsystem (Layer 3).

Maps world coordinates to the renderer's pixel viewport and back, with follow
(exponential smoothing), zoom, rotation, and noise-driven shake. Builds on
``termsim.math`` only.
"""

from __future__ import annotations

from .camera import Camera

__all__ = ["Camera"]
