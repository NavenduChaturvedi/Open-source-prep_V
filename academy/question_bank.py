"""Local engineering question-bank validation and import.

The engineering question bank is intentionally independent of programme
weeks, days and quiz activities.  Its source-of-truth format is newline-
delimited JSON (JSONL), one question per line, matching the supplied
``mad-1.jsonl``, ``dbms.jsonl`` and ``pdsa.jsonl`` samples.

Answers and explanations stay in the local SQLite database
(``question_banks`` / ``question_bank_questions``).  Nothing in this module is
read by the daily programme loader or exposed by the programme API.
"""

from __future__ import annotations

import hashlib
import json
import math
import re
import sqlite3
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Sequence

QUESTION_KINDS = frozenset(
    {"mcq", "msq", "nat", "sql", "comprehension_parent"}
)
ANSWER_TYPES = frozenset({"options", "numeric", "sql", "none"})
_BANK_ID_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")

# Fields mapped to dedicated columns.  Everything else is retained losslessly
# in extra_json so future question metadata never requires a migration.
_MAPPED_FIELDS = frozenset(
    {
        "id",
        "kind",
        "stem_md",
        "options",
        "answer",
        "explanation_md",
        "topic_ids",
        "source",
    }
)


class QuestionBankValidationError(ValueError):
    """Raised when a question-bank source file fails validation."""

    def __init__(self, errors: Iterable[str]):
        self.errors = tuple(errors)
        lines = "\n".join(f"- {error}" for error in self.errors)
        super().__init__(f"Invalid question bank:\n{lines}")


@dataclass(frozen=True)
class ValidatedQuestionBank:
    """A validated bank ready to be written to SQLite."""

    bank_id: str
    title: str
    source_path: str
    version: str
    records: tuple[dict[str, Any], ...]


@dataclass(frozen=True)
class QuestionBankImportResult:
    bank_id: str
    title: str
    version: str
    question_count: int
    status: str  # "imported", "updated" or "unchanged"


def _canonical_json(value: Any) -> str:
    return json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    )


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _is_number(value: Any) -> bool:
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(float(value))
    )


def _nonempty_str(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _validate_options(
    record: dict[str, Any], prefix: str, errors: list[str]
) -> dict[str, bool] | None:
    """Validate mcq/msq options and return option-id -> is_correct."""
    raw_options = record.get("options")
    if not isinstance(raw_options, list) or len(raw_options) < 2:
        errors.append(f"{prefix}: 'options' must be a list of at least two options")
        return None
    correctness: dict[str, bool] = {}
    valid = True
    for index, option in enumerate(raw_options):
        option_prefix = f"{prefix}.options[{index}]"
        if not isinstance(option, dict):
            errors.append(f"{option_prefix}: must be an object")
            valid = False
            continue
        unknown = sorted(set(option) - {"id", "text_md", "is_correct"})
        if unknown:
            errors.append(
                f"{option_prefix}: unknown field(s): {', '.join(unknown)}"
            )
            valid = False
        option_id = option.get("id")
        if not _nonempty_str(option_id):
            errors.append(f"{option_prefix}: 'id' must be a non-empty string")
            valid = False
        elif option_id in correctness:
            errors.append(
                f"{option_prefix}: duplicate option id '{option_id}'"
            )
            valid = False
        if not _nonempty_str(option.get("text_md")):
            errors.append(f"{option_prefix}: 'text_md' must be a non-empty string")
            valid = False
        if not isinstance(option.get("is_correct"), bool):
            errors.append(f"{option_prefix}: 'is_correct' must be true or false")
            valid = False
        if _nonempty_str(option_id) and isinstance(option.get("is_correct"), bool):
            correctness[option_id] = option["is_correct"]
    return correctness if valid else None


def _validate_answer(
    record: dict[str, Any],
    prefix: str,
    errors: list[str],
) -> None:
    kind = record.get("kind")
    answer = record.get("answer")
    if not isinstance(answer, dict):
        errors.append(f"{prefix}: 'answer' must be an object")
        return
    answer_type = answer.get("type")
    if answer_type not in ANSWER_TYPES:
        errors.append(
            f"{prefix}: 'answer.type' must be one of: "
            + ", ".join(sorted(ANSWER_TYPES))
        )
        return

    if kind in {"mcq", "msq"}:
        if "options" not in record or record.get("options") is None:
            errors.append(f"{prefix}: 'options' is required for {kind} questions")
        correctness = _validate_options(record, prefix, errors)
        allowed_keys = {"type", "option_ids"}
        unknown = sorted(set(answer) - allowed_keys)
        if unknown:
            errors.append(
                f"{prefix}: unknown answer field(s): {', '.join(unknown)}"
            )
        if answer_type != "options":
            errors.append(f"{prefix}: answer.type must be 'options' for {kind}")
            return
        option_ids = answer.get("option_ids")
        if (
            not isinstance(option_ids, list)
            or not option_ids
            or not all(_nonempty_str(item) for item in option_ids)
        ):
            errors.append(
                f"{prefix}: 'answer.option_ids' must be a non-empty list of strings"
            )
            return
        if len(set(option_ids)) != len(option_ids):
            errors.append(f"{prefix}: duplicate ids in 'answer.option_ids'")
            return
        if correctness is not None:
            known = set(correctness)
            if any(item not in known for item in option_ids):
                errors.append(
                    f"{prefix}: 'answer.option_ids' contains an unknown option id"
                )
            correct_ids = {key for key, value in correctness.items() if value}
            if set(option_ids) != correct_ids:
                errors.append(
                    f"{prefix}: 'answer.option_ids' must match options marked "
                    "is_correct"
                )
            if kind == "mcq" and len(option_ids) != 1:
                errors.append(f"{prefix}: mcq questions must have exactly one answer")
            if kind == "msq" and not option_ids:
                errors.append(f"{prefix}: msq questions must have at least one answer")
        return

    if kind == "nat":
        if record.get("options") is not None:
            errors.append(f"{prefix}: 'options' must be null for nat questions")
        unknown = sorted(set(answer) - {"type", "value", "tolerance"})
        if unknown:
            errors.append(
                f"{prefix}: unknown answer field(s): {', '.join(unknown)}"
            )
        if answer_type != "numeric":
            errors.append(f"{prefix}: answer.type must be 'numeric' for nat")
        if not _is_number(answer.get("value")):
            errors.append(f"{prefix}: 'answer.value' must be a finite number")
        tolerance = answer.get("tolerance")
        if not _is_number(tolerance) or float(tolerance) < 0:
            errors.append(f"{prefix}: 'answer.tolerance' must be >= 0")
        return

    if kind == "sql":
        if record.get("options") is not None:
            errors.append(f"{prefix}: 'options' must be null for sql questions")
        unknown = sorted(
            set(answer) - {"type", "reference_query", "schema_id", "order_matters"}
        )
        if unknown:
            errors.append(
                f"{prefix}: unknown answer field(s): {', '.join(unknown)}"
            )
        if answer_type != "sql":
            errors.append(f"{prefix}: answer.type must be 'sql' for sql")
        if not _nonempty_str(answer.get("reference_query")):
            errors.append(
                f"{prefix}: 'answer.reference_query' must be a non-empty string"
            )
        if not _nonempty_str(answer.get("schema_id")):
            errors.append(f"{prefix}: 'answer.schema_id' must be a non-empty string")
        if not isinstance(answer.get("order_matters"), bool):
            errors.append(f"{prefix}: 'answer.order_matters' must be true or false")
        return

    if kind == "comprehension_parent":
        if record.get("options") is not None:
            errors.append(
                f"{prefix}: 'options' must be null for comprehension_parent"
            )
        if set(answer) != {"type"}:
            errors.append(
                f"{prefix}: comprehension_parent answer must only contain 'type'"
            )
        if answer_type != "none":
            errors.append(
                f"{prefix}: answer.type must be 'none' for comprehension_parent"
            )
        if record.get("parent_id") is not None:
            errors.append(
                f"{prefix}: comprehension_parent must not have a 'parent_id'"
            )
        if record.get("order_in_parent") is not None:
            errors.append(
                f"{prefix}: comprehension_parent must not have 'order_in_parent'"
            )


def _validate_record(
    record: Any,
    prefix: str,
    errors: list[str],
) -> dict[str, Any] | None:
    if not isinstance(record, dict):
        errors.append(f"{prefix}: each line must be a JSON object")
        return None

    for field in ("id", "subject", "kind", "stem_md"):
        if not _nonempty_str(record.get(field)):
            errors.append(f"{prefix}: '{field}' must be a non-empty string")

    kind = record.get("kind")
    if _nonempty_str(kind) and kind not in QUESTION_KINDS:
        errors.append(
            f"{prefix}: unsupported question kind '{kind}' (expected one of: "
            + ", ".join(sorted(QUESTION_KINDS))
            + ")"
        )

    if not isinstance(record.get("explanation_md"), str):
        errors.append(f"{prefix}: 'explanation_md' must be a string")
    if "hint_md" in record and not isinstance(record.get("hint_md"), str):
        errors.append(f"{prefix}: 'hint_md' must be a string")

    topic_ids = record.get("topic_ids")
    if (
        not isinstance(topic_ids, list)
        or not topic_ids
        or not all(_nonempty_str(item) for item in topic_ids)
    ):
        errors.append(f"{prefix}: 'topic_ids' must be a non-empty list of strings")

    week = record.get("week")
    if not _is_int(week) or week < 1:
        errors.append(f"{prefix}: 'week' must be an integer >= 1")
    if not _nonempty_str(record.get("difficulty")):
        errors.append(f"{prefix}: 'difficulty' must be a non-empty string")

    if "status" in record and not _nonempty_str(record.get("status")):
        errors.append(f"{prefix}: 'status' must be a non-empty string")
    if "license_status" in record and not _nonempty_str(
        record.get("license_status")
    ):
        errors.append(f"{prefix}: 'license_status' must be a non-empty string")
    if "methods" in record:
        methods = record.get("methods")
        if not isinstance(methods, list) or not all(
            isinstance(item, str) for item in methods
        ):
            errors.append(f"{prefix}: 'methods' must be a list of strings")
    if "marks" in record and record.get("marks") is not None:
        marks = record.get("marks")
        if not _is_number(marks) or float(marks) < 0:
            errors.append(f"{prefix}: 'marks' must be null or a number >= 0")
    if "source" in record and not isinstance(record.get("source"), dict):
        errors.append(f"{prefix}: 'source' must be an object")
    if "extraction" in record and not isinstance(record.get("extraction"), dict):
        errors.append(f"{prefix}: 'extraction' must be an object")

    parent_id = record.get("parent_id")
    if parent_id is not None and not _nonempty_str(parent_id):
        errors.append(f"{prefix}: 'parent_id' must be null or a non-empty string")
    order = record.get("order_in_parent")
    if parent_id is not None:
        if not _is_int(order) or order < 1:
            errors.append(
                f"{prefix}: 'order_in_parent' must be an integer >= 1 when "
                "'parent_id' is set"
            )
    elif order is not None:
        errors.append(
            f"{prefix}: 'order_in_parent' must be null when 'parent_id' is null"
        )

    if kind in {"mcq", "msq"}:
        _validate_answer(record, prefix, errors)
    elif kind == "nat":
        _validate_answer(record, prefix, errors)
    elif kind == "sql":
        _validate_answer(record, prefix, errors)
    elif kind == "comprehension_parent":
        _validate_answer(record, prefix, errors)
    elif kind not in QUESTION_KINDS:
        # Already reported above; skip answer checks to avoid noise.
        pass
    else:
        _validate_answer(record, prefix, errors)

    return record


def validate_question_records(
    records: Sequence[Any],
    *,
    source_label: str = "question bank",
) -> list[dict[str, Any]]:
    """Validate records for one bank and return them as dictionaries.

    Raises ``QuestionBankValidationError`` with every issue found rather than
    stopping at the first malformed row.
    """
    errors: list[str] = []
    if not records:
        raise QuestionBankValidationError(["the file contains no questions"])

    validated: list[dict[str, Any]] = []
    for index, record in enumerate(records, start=1):
        parsed = _validate_record(record, f"{source_label}:line {index}", errors)
        if parsed is not None:
            validated.append(parsed)

    seen_ids: set[str] = set()
    for index, record in enumerate(validated, start=1):
        question_id = record.get("id")
        if _nonempty_str(question_id):
            if question_id in seen_ids:
                errors.append(
                    f"{source_label}:line {index}: duplicate question id "
                    f"'{question_id}'"
                )
            seen_ids.add(question_id)

    subjects = {
        record.get("subject").strip()
        for record in validated
        if _nonempty_str(record.get("subject"))
    }
    if len(subjects) > 1:
        errors.append(
            f"{source_label}: all questions in one bank file must share one "
            f"subject (found: {', '.join(sorted(subjects))})"
        )

    parents = {
        record.get("id"): record
        for record in validated
        if record.get("kind") == "comprehension_parent"
        and _nonempty_str(record.get("id"))
    }
    parent_orders: dict[str, set[int]] = {}
    for index, record in enumerate(validated, start=1):
        parent_id = record.get("parent_id")
        if parent_id is None:
            continue
        parent = parents.get(parent_id)
        if parent is None:
            errors.append(
                f"{source_label}:line {index}: 'parent_id' references an unknown "
                f"or non-parent question '{parent_id}'"
            )
            continue
        order = record.get("order_in_parent")
        if _is_int(order):
            orders = parent_orders.setdefault(parent_id, set())
            if order in orders:
                errors.append(
                    f"{source_label}:line {index}: duplicate order_in_parent "
                    f"{order} for parent '{parent_id}'"
                )
            orders.add(order)

    for index, record in enumerate(validated, start=1):
        if record.get("kind") not in QUESTION_KINDS:
            continue
        # _validate_record validates answers already; keep this second pass
        # explicit so malformed records cannot slip through when fields are
        # added in the future.
        if not _nonempty_str(record.get("stem_md")):
            errors.append(f"{source_label}:line {index}: 'stem_md' is required")

    if errors:
        raise QuestionBankValidationError(errors)
    return validated


def parse_question_bank_jsonl(path: str | Path) -> list[dict[str, Any]]:
    """Read, parse and validate one JSONL question-bank file."""
    source = Path(path)
    if not source.is_file():
        raise QuestionBankValidationError([f"file not found: {source}"])
    records: list[Any] = []
    errors: list[str] = []
    try:
        lines = source.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeError) as exc:
        raise QuestionBankValidationError(
            [f"{source}: could not read file: {exc}"]
        ) from exc
    for line_number, line in enumerate(lines, start=1):
        if not line.strip():
            continue
        try:
            records.append(json.loads(line))
        except json.JSONDecodeError as exc:
            errors.append(
                f"{source}:line {line_number}: invalid JSON: {exc.msg} "
                f"(column {exc.colno})"
            )
    if errors:
        raise QuestionBankValidationError(errors)
    return validate_question_records(records, source_label=str(source))


def _derive_bank_id(source: Path, records: Sequence[dict[str, Any]]) -> str:
    subjects = {record["subject"].strip() for record in records}
    if len(subjects) == 1:
        subject = next(iter(subjects))
        if _BANK_ID_PATTERN.fullmatch(subject):
            return subject
    stem = source.stem
    if _BANK_ID_PATTERN.fullmatch(stem):
        return stem
    raise QuestionBankValidationError(
        [
            f"{source}: could not derive a valid bank id; pass --bank-id explicitly"
        ]
    )


def _bank_version(records: Sequence[dict[str, Any]]) -> str:
    canonical = _canonical_json(list(records))
    digest = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    return f"sha256:{digest}"


def prepare_question_bank(
    path: str | Path,
    *,
    bank_id: str | None = None,
    title: str | None = None,
) -> ValidatedQuestionBank:
    """Validate a JSONL file and prepare metadata for import."""
    source = Path(path)
    records = parse_question_bank_jsonl(source)
    resolved_id = bank_id.strip() if bank_id is not None else _derive_bank_id(
        source, records
    )
    if not _BANK_ID_PATTERN.fullmatch(resolved_id):
        raise QuestionBankValidationError(
            [
                f"invalid bank id '{resolved_id}'; use letters, digits, '.', "
                "'_' or '-'"
            ]
        )
    resolved_title = (
        title.strip()
        if title is not None and title.strip()
        else f"{resolved_id} question bank"
    )
    return ValidatedQuestionBank(
        bank_id=resolved_id,
        title=resolved_title,
        source_path=str(source.resolve()),
        version=_bank_version(records),
        records=tuple(records),
    )


def _insert_question_rows(
    connection: sqlite3.Connection, bank: ValidatedQuestionBank
) -> None:
    rows = []
    for record in bank.records:
        options = record.get("options")
        source = record.get("source")
        extra = {
            key: value
            for key, value in record.items()
            if key not in _MAPPED_FIELDS
        }
        rows.append(
            (
                bank.bank_id,
                record["id"],
                record["kind"],
                record["stem_md"],
                _canonical_json(options) if options is not None else None,
                _canonical_json(record["answer"]),
                record["explanation_md"],
                _canonical_json(record["topic_ids"]),
                _canonical_json(source) if source is not None else None,
                _canonical_json(extra),
            )
        )
    connection.executemany(
        """
        INSERT INTO question_bank_questions (
            bank_id, question_id, type, prompt, options_json, answer_json,
            explanation, tags_json, source_ref, extra_json
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        rows,
    )


def _write_question_bank(
    connection: sqlite3.Connection, bank: ValidatedQuestionBank
) -> QuestionBankImportResult:
    existing = connection.execute(
        "SELECT version, title, source_path FROM question_banks WHERE id = ?",
        (bank.bank_id,),
    ).fetchone()
    existing_count = connection.execute(
        "SELECT COUNT(*) FROM question_bank_questions WHERE bank_id = ?",
        (bank.bank_id,),
    ).fetchone()[0]
    question_count = len(bank.records)
    if (
        existing is not None
        and existing["version"] == bank.version
        and existing["title"] == bank.title
        and existing["source_path"] == bank.source_path
        and existing_count == question_count
    ):
        return QuestionBankImportResult(
            bank_id=bank.bank_id,
            title=bank.title,
            version=bank.version,
            question_count=question_count,
            status="unchanged",
        )

    timestamp = _utc_now_iso()
    if existing is None:
        connection.execute(
            """
            INSERT INTO question_banks (
                id, title, source_path, version, imported_at
            ) VALUES (?, ?, ?, ?, ?)
            """,
            (
                bank.bank_id,
                bank.title,
                bank.source_path,
                bank.version,
                timestamp,
            ),
        )
        status = "imported"
    else:
        connection.execute(
            """
            UPDATE question_banks
            SET title = ?, source_path = ?, version = ?, imported_at = ?
            WHERE id = ?
            """,
            (
                bank.title,
                bank.source_path,
                bank.version,
                timestamp,
                bank.bank_id,
            ),
        )
        status = "updated"
    connection.execute(
        "DELETE FROM question_bank_questions WHERE bank_id = ?",
        (bank.bank_id,),
    )
    _insert_question_rows(connection, bank)
    return QuestionBankImportResult(
        bank_id=bank.bank_id,
        title=bank.title,
        version=bank.version,
        question_count=question_count,
        status=status,
    )


def import_question_banks(
    connection: sqlite3.Connection,
    paths: Sequence[str | Path],
    *,
    bank_id: str | None = None,
    title: str | None = None,
) -> list[QuestionBankImportResult]:
    """Validate every source first, then import all banks atomically.

    Re-importing unchanged content is a no-op (``status == "unchanged"``).
    Changed content replaces only that bank's question rows.
    """
    if not paths:
        raise QuestionBankValidationError(["no question-bank files supplied"])
    if bank_id is not None and len(paths) > 1:
        raise QuestionBankValidationError(
            ["--bank-id can only be used when importing a single file"]
        )
    if title is not None and len(paths) > 1:
        raise QuestionBankValidationError(
            ["--title can only be used when importing a single file"]
        )

    prepared: list[ValidatedQuestionBank] = []
    for path in paths:
        prepared.append(prepare_question_bank(path, bank_id=bank_id, title=title))

    bank_ids = [bank.bank_id for bank in prepared]
    duplicates = sorted(
        bank_id for bank_id in set(bank_ids) if bank_ids.count(bank_id) > 1
    )
    if duplicates:
        raise QuestionBankValidationError(
            [
                "multiple files resolve to the same bank id: "
                + ", ".join(duplicates)
            ]
        )

    own_transaction = not connection.in_transaction
    if own_transaction:
        connection.execute("BEGIN IMMEDIATE")
    else:
        connection.execute("SAVEPOINT question_bank_import")
    try:
        results = [_write_question_bank(connection, bank) for bank in prepared]
        if own_transaction:
            connection.commit()
        else:
            connection.execute("RELEASE SAVEPOINT question_bank_import")
    except BaseException:
        if own_transaction:
            if connection.in_transaction:
                connection.rollback()
        else:
            connection.execute("ROLLBACK TO SAVEPOINT question_bank_import")
            connection.execute("RELEASE SAVEPOINT question_bank_import")
        raise
    return results


def import_question_bank(
    connection: sqlite3.Connection,
    path: str | Path,
    *,
    bank_id: str | None = None,
    title: str | None = None,
) -> QuestionBankImportResult:
    """Import one question-bank JSONL file into a v2 database."""
    return import_question_banks(
        connection, [path], bank_id=bank_id, title=title
    )[0]


def list_question_banks(
    connection: sqlite3.Connection,
) -> list[dict[str, Any]]:
    """Return local question-bank metadata (never answer data)."""
    rows = connection.execute(
        """
        SELECT b.id, b.title, b.source_path, b.version, b.imported_at,
               COUNT(q.question_id) AS question_count
        FROM question_banks AS b
        LEFT JOIN question_bank_questions AS q ON q.bank_id = b.id
        GROUP BY b.id
        ORDER BY b.id
        """
    ).fetchall()
    return [
        {
            "id": row["id"],
            "title": row["title"],
            "source_path": row["source_path"],
            "version": row["version"],
            "imported_at": row["imported_at"],
            "question_count": row["question_count"],
        }
        for row in rows
    ]
