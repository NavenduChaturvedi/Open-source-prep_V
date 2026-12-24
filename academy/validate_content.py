"""Command-line validator for the curriculum content pack.

Usage:
    python -m academy.validate_content [content_dir]
"""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Sequence

from .content import validate_content

DEFAULT_CONTENT_DIR = Path(__file__).resolve().parent.parent / "content"


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Validate the GSoC Academy curriculum content pack."
    )
    parser.add_argument(
        "content_dir",
        nargs="?",
        default=str(DEFAULT_CONTENT_DIR),
        help="Path to the content directory (default: <project>/content).",
    )
    args = parser.parse_args(argv)

    result = validate_content(Path(args.content_dir))
    for warning in result.warnings:
        print(f"WARNING {warning}")
    for error in result.errors:
        print(f"ERROR   {error}")

    if result.ok and result.programme is not None:
        ready_weeks = sum(1 for week in result.programme.weeks if week.is_ready)
        outline_weeks = len(result.programme.weeks) - ready_weeks
        print(
            f"OK: {len(result.programme.weeks)} weeks, "
            f"{len(result.programme.activities)} activities, "
            f"{ready_weeks} ready, {outline_weeks} outline."
        )
        return 0

    print(
        f"FAILED: {len(result.errors)} error(s), "
        f"{len(result.warnings)} warning(s)."
    )
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
