"""Terminal capability detection and backend selection.

The renderer should pick the densest backend the terminal can actually display.
We default to braille when the output encoding is UTF-8 and the terminal is not
``dumb``, falling back to ASCII otherwise. The choice can always be forced via
the ``TERMSIM_BACKEND`` environment variable or an explicit argument.
"""

from __future__ import annotations

import os
import sys
from collections.abc import Mapping

from .backends import BACKENDS, AsciiBackend, Backend, BrailleBackend

#: Environment variable that overrides automatic backend selection.
BACKEND_ENV_VAR = "TERMSIM_BACKEND"


def _supports_unicode(env: Mapping[str, str]) -> bool:
    """Heuristic: does the environment look UTF-8 capable and non-dumb?"""
    if env.get("TERM", "") == "dumb":
        return False
    encoding = (getattr(sys.stdout, "encoding", None) or "").lower()
    if "utf" in encoding:
        return True
    for key in ("LC_ALL", "LC_CTYPE", "LANG"):
        if "utf" in env.get(key, "").lower():
            return True
    return False


def detect_backend(
    env: Mapping[str, str] | None = None,
    *,
    force: str | None = None,
) -> Backend:
    """Return the best available backend.

    Args:
        env: Environment mapping to inspect (defaults to ``os.environ``).
        force: Explicit backend name; falls back to the ``TERMSIM_BACKEND``
            environment variable, then automatic detection.

    Raises:
        ValueError: if a requested backend name is unknown.
    """
    environment = os.environ if env is None else env
    requested = force or environment.get(BACKEND_ENV_VAR)
    if requested:
        name = requested.lower()
        if name not in BACKENDS:
            raise ValueError(
                f"unknown backend {requested!r}; choose from {sorted(BACKENDS)}"
            )
        return BACKENDS[name]()
    if _supports_unicode(environment):
        return BrailleBackend()
    return AsciiBackend()


__all__ = ["BACKEND_ENV_VAR", "detect_backend"]
