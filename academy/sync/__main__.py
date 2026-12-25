"""Run one outbound sync pass for diagnostics or tests.

Usage:
    python -m academy.sync --once
"""

from __future__ import annotations

import argparse
import json

from academy import create_app


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Run one GSoC Academy outbound sync pass."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Run a single manual sync pass and exit.",
    )
    args = parser.parse_args()
    if not args.once:
        parser.print_help()
        return 2
    app = create_app(
        {
            "SYNC_ENABLED": True,
            "SYNC_BACKGROUND": False,
        }
    )
    service = app.extensions["academy_sync"]
    result = service.run_once(manual=True)
    print(json.dumps({"result": result, "status": service.status_payload()}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
