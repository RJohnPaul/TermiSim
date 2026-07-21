"""Command-line entry point: ``python -m termsim.builder [project.json]``.

Without flags this opens the interactive editor (loading the project if the
file exists; saving creates it). ``--play`` replays a saved project instead,
and ``--static`` prints a single frame, which also works without a TTY.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .app import BuilderApp
from .model import Project
from .player import play


def main(argv: list[str] | None = None) -> int:
    """Parse arguments and run the editor or the player; return an exit code."""
    parser = argparse.ArgumentParser(
        prog="python -m termsim.builder",
        description="Interactively build terminal animations.",
    )
    parser.add_argument(
        "path", nargs="?", help="project JSON to open (created on save)"
    )
    parser.add_argument(
        "--play", action="store_true", help="play the project instead of editing"
    )
    parser.add_argument(
        "--static", action="store_true", help="with --play: print one frame and exit"
    )
    args = parser.parse_args(argv)

    path = Path(args.path).expanduser() if args.path else None
    project = Project.load(path) if path is not None and path.exists() else None

    if args.play or args.static:
        if project is None:
            parser.error("--play needs an existing project file")
        play(project, animate=False if args.static else None)
        return 0

    if not sys.stdin.isatty() or not sys.stdout.isatty():
        print(
            "the builder needs an interactive terminal"
            " (use --play/--static for non-interactive output)",
            file=sys.stderr,
        )
        return 1

    BuilderApp.for_terminal(project, path=path).run()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
