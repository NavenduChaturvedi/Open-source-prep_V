from __future__ import annotations

from academy.cloud_import import (
    CloudImportPlanError,
    build_dry_run_report,
    build_import_payload,
)


NAVENDU = "2e96642d-e75c-4114-9fa0-b969c9b68983"
VAISHNAVI = "c2734f88-6b53-482a-8b51-6ecdef868dc9"


def test_dry_run_report_validates_and_assigns_all_existing_content() -> None:
    report = build_dry_run_report(
        navendu_owner_id=NAVENDU,
        vaishnavi_owner_id=VAISHNAVI,
    )

    assert report["mode"] == "dry-run"
    assert report["source_mutated"] is False
    assert report["supabase_contacted"] is False
    assert report["ownership"]["navendu_owner_id"] == NAVENDU
    assert report["ownership"]["vaishnavi_owner_id"] == VAISHNAVI
    assert report["question_bank_totals"] == {
        "bank_count": 3,
        "source_record_count": 576,
        "planned_import_count": 576,
        "failed_records": 0,
        "duplicate_records": 0,
    }
    assert {bank["import_key"] for bank in report["question_banks"]} == {
        "mad-1",
        "dbms",
        "pdsa",
    }
    assert {bank["owner_id"] for bank in report["question_banks"]} == {NAVENDU}
    assert report["curriculum"]["owner_id"] == VAISHNAVI
    assert report["curriculum"]["weeks"] == 12
    assert report["curriculum"]["activities"] == 233
    assert report["curriculum"]["ready_weeks"] == list(range(1, 11))
    assert report["curriculum"]["outline_weeks"] == [11, 12]


def test_dry_run_rejects_ambiguous_ownership() -> None:
    try:
        build_dry_run_report(
            navendu_owner_id=NAVENDU,
            vaishnavi_owner_id=NAVENDU,
        )
    except CloudImportPlanError as exc:
        assert "distinct" in str(exc)
    else:  # pragma: no cover
        raise AssertionError("Expected ambiguous ownership to be rejected")


def test_import_payload_is_complete_and_uses_deterministic_owner_scoped_rows() -> None:
    payload = build_import_payload(
        navendu_owner_id=NAVENDU,
        vaishnavi_owner_id=VAISHNAVI,
    )

    assert len(payload["programmes"]) == 1
    assert len(payload["programme_weeks"]) == 12
    assert len(payload["activities"]) == 233
    assert len(payload["curriculum_quizzes"]) == 10
    assert len(payload["curriculum_quiz_questions"]) == 210
    assert len(payload["question_banks"]) == 3
    assert len(payload["question_bank_questions"]) == 576
    assert {row["owner_id"] for row in payload["question_banks"]} == {NAVENDU}
    assert {row["owner_id"] for row in payload["programmes"]} == {VAISHNAVI}
    assert all("is_correct" in (row["options"] or [{}])[0] for row in payload["question_bank_questions"] if row["options"])
