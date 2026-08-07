"""Command-line interface."""

from __future__ import annotations

import argparse

from . import __version__
from .workflow import analyze_aspect_ratio


def parser() -> argparse.ArgumentParser:
    root = argparse.ArgumentParser(prog="sem", description="Auditable SEM image analysis")
    root.add_argument("--version", action="version", version=__version__)
    commands = root.add_subparsers(dest="command", required=True)
    analyze = commands.add_parser("analyze", help="run a frozen analysis workflow")
    workflows = analyze.add_subparsers(dest="workflow", required=True)
    aspect = workflows.add_parser(
        "aspect-ratio", help="paired-field external-aggregate aspect ratio")
    aspect.add_argument("manifest", help="explicit CSV image manifest")
    aspect.add_argument("--config", required=True, help="validated TOML profile declaration")
    aspect.add_argument("--output", "-o", required=True, help="new result directory")
    return root


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    if args.command == "analyze" and args.workflow == "aspect-ratio":
        result = analyze_aspect_ratio(args.manifest, args.config, args.output)
        print(f"Completed aggregate aspect-ratio analysis: {result}")
        return 0
    raise RuntimeError("unreachable command state")


if __name__ == "__main__":
    raise SystemExit(main())
