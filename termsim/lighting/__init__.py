"""Lighting subsystem (Layer 3).

2D illumination approximated for the character grid: point lights with linear
falloff, an ambient term, and coarse box occluders for hard-shadow approximation.
Drawing code dims base colors with :meth:`LightField.shade`.
"""

from __future__ import annotations

from .light import Light, LightField

__all__ = ["Light", "LightField"]
