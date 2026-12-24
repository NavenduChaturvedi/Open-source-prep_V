"""Command-line importer for local engineering question banks.

Usage:
    python -m academy.question_bank_import <file.jsonl> [more.jsonl ...]
    python -m academy.question_bank_import <file.jsonl> --db path/to/db.sqlite3
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path
from typing import Sequence

from .db import connect, init_db
from .question_bank import (
    QuestionBankValidationError,
    import_question_banks,
)

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DATABASE = PROJECT_ROOT / "data" / "academy.sqlite3"


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Validate and import engineering question-bank JSONL files into "
            "the local SQLite question bank tables."
        )
    )
    parser.add_argument(
        "paths",
        nargs="+",
        help="One or more question-bank .jsonl files.",
    )
    parser.add_argument(
        "--db",
        default=os.environ.get("ACADEMY_DATABASE", str(DEFAULT_DATABASE)),
        help="Local SQLite database path (default: data/academy.sqlite3).",
    )
    parser.add_argument(
        "--bank-id",
        default=None,
        help="Override the derived bank id (single file only).",
    )
    parser.add_argument(
        "--title",
        default=None,
        help="Override the bank title (single file only).",
    )
    args = parser.parse_args(argv)

    db_path = Path(args.db)
    try:
        init_db(db_path)
        connection = connect(db_path)
        try:
            results = import_question_banks(
                connection,
                [Path(path) for path in args.paths],
                bank_id=args.bank_id,
                title=args.title,
            )
        finally:
            connection.close()
    except QuestionBankValidationError as exc:
        print(f"FAILED: {exc}", file=sys.stderr)
        return 1
    except Exception as exc:  # pragma: no cover - defensive CLI reporting
        print(f"FAILED: {exc}", file=sys.stderr)
        return 1

    for result in results:
        print(
            f"{result.status.upper()}: {result.bank_id} "
            f"({result.question_count} questions, {result.version})"
        )
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
