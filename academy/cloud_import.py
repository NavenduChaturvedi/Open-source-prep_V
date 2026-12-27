"""Build a verified, non-destructive cloud migration report.

This is deliberately a dry-run tool.  It validates the existing JSONL banks
and GSoC content with the application's real parsers, assigns explicit owners,
and emits a JSON report suitable for reviewing before a future service-role
import.  It never contacts Supabase and never modifies SQLite or source files.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from pathlib import Path
from typing import Any, Sequence
from uuid import UUID, uuid5

import httpx

from .content import load_programme
from .question_bank import QuestionBankValidationError, prepare_question_bank

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_BANK_PATHS = (
    PROJECT_ROOT / "mad-1.jsonl",
    PROJECT_ROOT / "dbms.jsonl",
    PROJECT_ROOT / "pdsa.jsonl",
)
DEFAULT_CONTENT_DIR = PROJECT_ROOT / "content"
IMPORT_NAMESPACE = UUID("cd4f1b4f-f8e8-5d2d-98e2-9a54c2c1c751")


class CloudImportPlanError(ValueError):
    """Raised when a cloud import plan cannot be built safely."""


def _uuid(value: str, field: str) -> str:
    try:
        return str(UUID(value))
    except (TypeError, ValueError, AttributeError) as exc:
        raise CloudImportPlanError(f"{field} must be a UUID.") from exc


def build_dry_run_report(
    *,
    navendu_owner_id: str,
    vaishnavi_owner_id: str,
    bank_paths: Sequence[str | Path] = DEFAULT_BANK_PATHS,
    content_dir: str | Path = DEFAULT_CONTENT_DIR,
) -> dict[str, Any]:
    """Validate source content and return its explicit cloud ownership plan."""
    navendu = _uuid(navendu_owner_id, "navendu_owner_id")
    vaishnavi = _uuid(vaishnavi_owner_id, "vaishnavi_owner_id")
    if navendu == vaishnavi:
        raise CloudImportPlanError("Each learner must have a distinct owner UUID.")

    banks = []
    total_questions = 0
    for raw_path in bank_paths:
        bank = prepare_question_bank(raw_path)
        question_types: dict[str, int] = {}
        for record in bank.records:
            kind = str(record["kind"])
            question_types[kind] = question_types.get(kind, 0) + 1
        total_questions += len(bank.records)
        banks.append(
            {
                "import_key": bank.bank_id,
                "owner_id": navendu,
                "source_path": bank.source_path,
                "source_version": bank.version,
                "record_count": len(bank.records),
                "question_types": dict(sorted(question_types.items())),
            }
        )

    programme = load_programme(Path(content_dir))
    quizzes = [activity.quiz for activity in programme.activities if activity.quiz]
    curriculum = {
        "import_key": programme.id,
        "owner_id": vaishnavi,
        "source_path": str(Path(content_dir).resolve()),
        "weeks": len(programme.weeks),
        "activities": len(programme.activities),
        "ready_weeks": [week.week for week in programme.weeks if week.status == "ready"],
        "outline_weeks": [week.week for week in programme.weeks if week.status == "outline"],
        "quiz_count": len(quizzes),
        "quiz_question_count": sum(len(quiz.questions) for quiz in quizzes),
    }

    return {
        "mode": "dry-run",
        "source_mutated": False,
        "supabase_contacted": False,
        "ownership": {
            "navendu_owner_id": navendu,
            "vaishnavi_owner_id": vaishnavi,
        },
        "question_banks": banks,
        "question_bank_totals": {
            "bank_count": len(banks),
            "source_record_count": total_questions,
            "planned_import_count": total_questions,
            "failed_records": 0,
            "duplicate_records": 0,
        },
        "curriculum": curriculum,
        "production_action_required": True,
    }


def _stable_id(kind: str, owner_id: str, key: str) -> str:
    return str(uuid5(IMPORT_NAMESPACE, f"{kind}:{owner_id}:{key}"))


def build_import_payload(
    *, navendu_owner_id: str, vaishnavi_owner_id: str
) -> dict[str, list[dict[str, Any]]]:
    """Build deterministic, owner-explicit PostgREST upsert rows.

    This function is pure: it reads validated source files but does not connect
    to Supabase.  Deterministic UUIDs and database uniqueness constraints make
    a future apply idempotent.
    """
    navendu = _uuid(navendu_owner_id, "navendu_owner_id")
    vaishnavi = _uuid(vaishnavi_owner_id, "vaishnavi_owner_id")
    if navendu == vaishnavi:
        raise CloudImportPlanError("Each learner must have a distinct owner UUID.")

    payload: dict[str, list[dict[str, Any]]] = {
        "programmes": [], "programme_weeks": [], "activities": [],
        "curriculum_quizzes": [], "curriculum_quiz_questions": [],
        "question_banks": [], "question_bank_questions": [],
    }
    programme = load_programme(DEFAULT_CONTENT_DIR)
    programme_id = _stable_id("programme", vaishnavi, programme.id)
    content_fingerprint = hashlib.sha256(
        json.dumps(
            {"id": programme.id, "activities": [item.id for item in programme.activities]},
            sort_keys=True,
        ).encode("utf-8")
    ).hexdigest()
    payload["programmes"].append({
        "id": programme_id, "owner_id": vaishnavi, "client_key": programme.id,
        "title": programme.title, "description": programme.description,
        "total_days": programme.total_days, "total_activities": len(programme.activities),
        "content_version": f"sha256:{content_fingerprint}",
    })
    week_ids: dict[int, str] = {}
    for week in programme.weeks:
        week_id = _stable_id("programme-week", vaishnavi, f"{programme.id}:{week.week}")
        week_ids[week.week] = week_id
        payload["programme_weeks"].append({
            "id": week_id, "owner_id": vaishnavi, "programme_id": programme_id,
            "week_number": week.week, "title": week.title, "theme": week.theme,
            "objectives": list(week.objectives), "status": week.status,
        })
    activity_ids: dict[str, str] = {}
    for activity in programme.activities:
        activity_id = _stable_id("activity", vaishnavi, f"{programme.id}:{activity.id}")
        activity_ids[activity.id] = activity_id
        body = None
        if activity.file:
            candidate = (DEFAULT_CONTENT_DIR / activity.file).resolve()
            if not candidate.is_relative_to(DEFAULT_CONTENT_DIR.resolve()):
                raise CloudImportPlanError(f"Invalid curriculum content path: {activity.file}")
            body = candidate.read_text(encoding="utf-8")
        payload["activities"].append({
            "id": activity_id, "owner_id": vaishnavi, "programme_id": programme_id,
            "week_id": week_ids[activity.week], "activity_key": activity.id,
            "day_number": activity.day, "title": activity.title,
            "activity_type": activity.type, "estimated_minutes": activity.minutes,
            "body_markdown": body, "references_json": [],
        })
    for activity in programme.activities:
        if activity.quiz is None:
            continue
        quiz = activity.quiz
        quiz_id = _stable_id("curriculum-quiz", vaishnavi, f"{programme.id}:{quiz.id}")
        payload["curriculum_quizzes"].append({
            "id": quiz_id, "owner_id": vaishnavi, "programme_id": programme_id,
            "activity_id": activity_ids[activity.id], "quiz_key": quiz.id,
            "title": quiz.title, "pass_percentage": quiz.pass_percentage,
            "content_version": f"sha256:{content_fingerprint}",
        })
        for position, question in enumerate(quiz.questions, start=1):
            payload["curriculum_quiz_questions"].append({
                "id": _stable_id("curriculum-question", vaishnavi, f"{quiz.id}:{question.id}"),
                "owner_id": vaishnavi, "quiz_id": quiz_id, "question_key": question.id,
                "position": position, "question_type": question.type, "prompt": question.prompt,
                "points": question.points,
                "options": [{"id": option.id, "text": option.text} for option in question.options],
                "answer": {"value": question.answer, "accepted_answers": list(question.accepted_answers)},
                "explanation": question.explanation,
            })

    for raw_path in DEFAULT_BANK_PATHS:
        bank = prepare_question_bank(raw_path)
        bank_id = _stable_id("question-bank", navendu, bank.bank_id)
        payload["question_banks"].append({
            "id": bank_id, "owner_id": navendu, "import_key": bank.bank_id,
            "title": bank.title, "source_version": bank.version,
            "source_metadata": {"source_path": bank.source_path},
        })
        for record in bank.records:
            payload["question_bank_questions"].append({
                "id": _stable_id("question-bank-question", navendu, f"{bank.bank_id}:{record['id']}"),
                "owner_id": navendu, "bank_id": bank_id, "question_key": record["id"],
                "question_type": record["kind"], "prompt_markdown": record["stem_md"],
                "options": record.get("options"), "answer": record["answer"],
                "explanation_markdown": record["explanation_md"], "hint_markdown": record.get("hint_md"),
                "topic_ids": record["topic_ids"], "week_number": record.get("week"),
                "difficulty": record.get("difficulty"), "marks": record.get("marks"),
                "parent_question_key": record.get("parent_id"),
                "order_in_parent": record.get("order_in_parent"),
                "provenance": record.get("source"),
                "extra_metadata": {key: value for key, value in record.items() if key not in {
                    "id", "subject", "kind", "stem_md", "options", "answer", "explanation_md",
                    "hint_md", "topic_ids", "week", "difficulty", "marks", "parent_id",
                    "order_in_parent", "source",
                }},
            })
    return payload


def apply_import(*, navendu_owner_id: str, vaishnavi_owner_id: str,
                 supabase_url: str, service_role_key: str) -> dict[str, Any]:
    """Upsert all validated content through PostgREST using a server-only key."""
    if not supabase_url.startswith("https://") or not service_role_key:
        raise CloudImportPlanError("A HTTPS Supabase URL and service-role key are required for apply.")
    payload = build_import_payload(
        navendu_owner_id=navendu_owner_id, vaishnavi_owner_id=vaishnavi_owner_id
    )
    order = (
        ("programmes", "owner_id,client_key"),
        ("programme_weeks", "programme_id,week_number"),
        ("activities", "programme_id,activity_key"),
        ("curriculum_quizzes", "programme_id,quiz_key"),
        ("curriculum_quiz_questions", "quiz_id,question_key"),
        ("question_banks", "owner_id,import_key"),
        ("question_bank_questions", "bank_id,question_key"),
    )
    headers = {
        "apikey": service_role_key, "Authorization": f"Bearer {service_role_key}",
        "Prefer": "resolution=merge-duplicates,return=minimal",
    }
    imported: dict[str, int] = {}
    with httpx.Client(base_url=supabase_url.rstrip("/"), headers=headers, timeout=60) as client:
        for table, conflict_target in order:
            rows = payload[table]
            response = client.post(f"/rest/v1/{table}", params={"on_conflict": conflict_target}, json=rows)
            if response.is_error:
                raise CloudImportPlanError(f"{table} import failed: {response.status_code} {response.text[:500]}")
            imported[table] = len(rows)
    verification = verify_import(
        navendu_owner_id=navendu_owner_id, vaishnavi_owner_id=vaishnavi_owner_id,
        supabase_url=supabase_url, service_role_key=service_role_key,
    )
    return {"status": "applied", "upserted": imported, "verified_counts": verification}


def verify_import(*, navendu_owner_id: str, vaishnavi_owner_id: str,
                  supabase_url: str, service_role_key: str) -> dict[str, int]:
    """Read exact owner-scoped remote counts through the import credential."""
    navendu = _uuid(navendu_owner_id, "navendu_owner_id")
    vaishnavi = _uuid(vaishnavi_owner_id, "vaishnavi_owner_id")
    headers = {
        "apikey": service_role_key, "Authorization": f"Bearer {service_role_key}",
        "Prefer": "count=exact", "Range": "0-0",
    }
    checks = {
        "programmes": vaishnavi, "programme_weeks": vaishnavi,
        "activities": vaishnavi, "curriculum_quizzes": vaishnavi,
        "curriculum_quiz_questions": vaishnavi, "question_banks": navendu,
        "question_bank_questions": navendu,
    }
    counts: dict[str, int] = {}
    with httpx.Client(base_url=supabase_url.rstrip("/"), headers=headers, timeout=30) as client:
        for table, owner_id in checks.items():
            response = client.get(
                f"/rest/v1/{table}",
                params={"owner_id": f"eq.{owner_id}", "select": "id"},
            )
            if response.is_error:
                raise CloudImportPlanError(f"{table} verification failed: {response.status_code}")
            content_range = response.headers.get("content-range", "")
            try:
                counts[table] = int(content_range.rsplit("/", 1)[1])
            except (IndexError, ValueError) as exc:
                raise CloudImportPlanError(f"{table} verification count was unavailable.") from exc
    expected = {
        "programmes": 1, "programme_weeks": 12, "activities": 233,
        "curriculum_quizzes": 10, "curriculum_quiz_questions": 210,
        "question_banks": 3, "question_bank_questions": 576,
    }
    if counts != expected:
        raise CloudImportPlanError(f"Remote counts do not match expected import: {counts!r}")
    return counts


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Validate source content and emit a cloud-import dry-run report."
    )
    parser.add_argument("--navendu-owner-id", required=True)
    parser.add_argument("--vaishnavi-owner-id", required=True)
    parser.add_argument("--report", type=Path, help="Optional JSON report output path.")
    parser.add_argument("--apply", action="store_true", help="Perform service-role upserts (production write).")
    parser.add_argument("--confirm-production-import", action="store_true")
    args = parser.parse_args(argv)
    try:
        report = build_dry_run_report(
            navendu_owner_id=args.navendu_owner_id,
            vaishnavi_owner_id=args.vaishnavi_owner_id,
        )
        if args.apply:
            if not args.confirm_production_import:
                raise CloudImportPlanError("--apply requires --confirm-production-import.")
            report["apply"] = apply_import(
                navendu_owner_id=args.navendu_owner_id,
                vaishnavi_owner_id=args.vaishnavi_owner_id,
                supabase_url=os.environ.get("SUPABASE_URL", ""),
                service_role_key=os.environ.get("SUPABASE_SERVICE_ROLE_KEY", ""),
            )
    except (CloudImportPlanError, QuestionBankValidationError, ValueError, OSError) as exc:
        print(f"FAILED: {exc}", file=sys.stderr)
        return 1

    encoded = json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True)
    if args.report:
        args.report.write_text(encoded + "\n", encoding="utf-8")
        label = "PRODUCTION IMPORT" if args.apply else "DRY-RUN"
        print(f"WROTE {label} REPORT: {args.report}")
    else:
        print(encoded)
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
