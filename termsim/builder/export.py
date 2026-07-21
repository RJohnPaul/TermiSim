"""Exporting a builder project as a standalone, runnable Python script.

The generated script embeds the project as a plain dict literal and replays it
through :func:`termsim.builder.play`, so it stays a few lines long and picks up
player improvements for free. JSON output happens to be a valid Python literal
for our payload (no booleans or nulls), which keeps the embedding trivial and
robust against quotes in text items.
"""

from __future__ import annotations

import json
from pathlib import Path

from .model import Project

_TEMPLATE = '''#!/usr/bin/env python3
"""{name} - a terminal animation created with the TermSim animation builder.

Run in a terminal to play once; ``--loop`` repeats until Ctrl-C and
``--static`` prints a single frame.
"""

from __future__ import annotations

import sys

from termsim.builder import Project, play

PROJECT = {payload}


def main() -> None:
    animate = None
    if "--static" in sys.argv:
        animate = False
    elif "--animate" in sys.argv:
        animate = True
    play(
        Project.from_dict(PROJECT),
        animate=animate,
        loops=0 if "--loop" in sys.argv else 1,
    )


if __name__ == "__main__":
    main()
'''


def script_source(project: Project) -> str:
    """The full text of a standalone script that replays ``project``."""
    payload = json.dumps(project.to_dict(), indent=4)
    return _TEMPLATE.format(name=project.name, payload=payload)


def write_script(project: Project, path: Path) -> None:
    """Write :func:`script_source` to ``path``."""
    path.write_text(script_source(project), encoding="utf-8")


__all__ = ["script_source", "write_script"]
