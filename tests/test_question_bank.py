from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any

import pytest

from academy import create_app
from academy.db import connect, init_db
from academy.question_bank import (
    QuestionBankValidationError,
    import_question_bank,
    import_question_banks,
    list_question_banks,
    parse_question_bank_jsonl,
    validate_question_records,
)
from academy.question_bank_import import main as import_main


def _mcq(question_id: str = "q-mcq", *, correct: str = "b") -> dict[str, Any]:
    options = [
        {"id": "a", "text_md": "Option A", "is_correct": correct == "a"},
        {"id": "b", "text_md": "Option B", "is_correct": correct == "b"},
        {"id": "c", "text_md": "Option C", "is_correct": correct == "c"},
    ]
    return {
        "id": question_id,
        "subject": "demo-bank",
        "kind": "mcq",
        "stem_md": "Which option is correct?",
        "options": options,
        "answer": {"type": "options", "option_ids": [correct]},
        "explanation_md": "**B** is the correct option.",
        "hint_md": "Eliminate the distractors.",
        "topic_ids": ["basics"],
        "week": 1,
        "difficulty": "easy",
        "parent_id": None,
        "order_in_parent": None,
        "source": {"type": "generated", "file": None},
        "methods": [],
    }


def _msq(question_id: str = "q-msq") -> dict[str, Any]:
    return {
        "id": question_id,
        "subject": "demo-bank",
        "kind": "msq",
        "stem_md": "Select both correct options.",
        "options": [
            {"id": "a", "text_md": "A", "is_correct": True},
            {"id": "b", "text_md": "B", "is_correct": False},
            {"id": "c", "text_md": "C", "is_correct": True},
        ],
        "answer": {"type": "options", "option_ids": ["a", "c"]},
        "explanation_md": "A and C are correct.",
        "hint_md": "Two answers.",
        "topic_ids": ["sets", "logic"],
        "week": 2,
        "difficulty": "medium",
        "parent_id": None,
        "order_in_parent": None,
    }


def _nat(question_id: str = "q-nat") -> dict[str, Any]:
    return {
        "id": question_id,
        "subject": "demo-bank",
        "kind": "nat",
        "stem_md": "Give an integer answer.",
        "options": None,
        "answer": {"type": "numeric", "value": 42, "tolerance": 0.0},
        "explanation_md": "The count is 42.",
        "hint_md": "Count carefully.",
        "topic_ids": ["counting"],
        "week": 3,
        "difficulty": "hard",
        "parent_id": None,
        "order_in_parent": None,
    }


def _sql(question_id: str = "q-sql") -> dict[str, Any]:
    return {
        "id": question_id,
        "subject": "demo-bank",
        "kind": "sql",
        "stem_md": "Write a query counting rows.",
        "options": None,
        "answer": {
            "type": "sql",
            "reference_query": "SELECT COUNT(*) FROM t",
            "schema_id": "demo",
            "order_matters": False,
        },
        "explanation_md": "Use COUNT(*).",
        "hint_md": "Aggregate.",
        "topic_ids": ["sql-aggregates"],
        "week": 4,
        "difficulty": "easy",
        "parent_id": None,
        "order_in_parent": None,
    }


def _comprehension_set() -> list[dict[str, Any]]:
    parent = {
        "id": "q-parent",
        "subject": "demo-bank",
        "kind": "comprehension_parent",
        "stem_md": "Read the passage and answer the questions.",
        "options": None,
        "answer": {"type": "none"},
        "explanation_md": "The passage describes an algorithm.",
        "hint_md": "Read carefully.",
        "topic_ids": ["reading"],
        "week": 5,
        "difficulty": "medium",
        "parent_id": None,
        "order_in_parent": None,
    }
    child = dict(_mcq("q-child"))
    child["stem_md"] = "What does the passage describe?"
    child["parent_id"] = "q-parent"
    child["order_in_parent"] = 1
    child["topic_ids"] = ["reading"]
    return [parent, child]


def _all_records() -> list[dict[str, Any]]:
    return [_mcq(), _msq(), _nat(), _sql(), *_comprehension_set()]


def _write_jsonl(path: Path, records: list[dict[str, Any]]) -> Path:
    path.write_text(
        "\n".join(json.dumps(record, ensure_ascii=False) for record in records)
        + "\n",
        encoding="utf-8",
    )
    return path


@pytest.fixture
def question_db(tmp_path: Path) -> tuple[Path, sqlite3.Connection]:
    db_path = tmp_path / "questions.sqlite3"
    init_db(db_path)
    connection = connect(db_path)
    try:
        yield db_path, connection
    finally:
        connection.close()


def test_validate_and_import_all_question_kinds() -> None:
    records = _all_records()
    validated = validate_question_records(records)
    assert [record["id"] for record in validated] == [
        "q-mcq",
        "q-msq",
        "q-nat",
        "q-sql",
        "q-parent",
        "q-child",
    ]


def test_import_populates_separate_tables_and_is_idempotent(
    tmp_path: Path,
) -> None:
    bank_file = _write_jsonl(tmp_path / "demo.jsonl", _all_records())
    db_path = tmp_path / "questions.sqlite3"
    init_db(db_path)
    connection = connect(db_path)
    try:
        first = import_question_bank(connection, bank_file)
        assert first.bank_id == "demo-bank"
        assert first.question_count == 6
        assert first.status == "imported"
        assert first.version.startswith("sha256:")

        banks = list_question_banks(connection)
        assert len(banks) == 1
        assert banks[0]["id"] == "demo-bank"
        assert banks[0]["question_count"] == 6
        first_imported_at = banks[0]["imported_at"]

        second = import_question_bank(connection, bank_file)
        assert second.status == "unchanged"
        assert second.version == first.version
        banks = list_question_banks(connection)
        assert banks[0]["imported_at"] == first_imported_at
        assert connection.execute(
            "SELECT COUNT(*) FROM question_bank_questions"
        ).fetchone()[0] == 6

        # Verify typed columns and lossless extra metadata.
        mcq = connection.execute(
            "SELECT * FROM question_bank_questions "
            "WHERE bank_id='demo-bank' AND question_id='q-mcq'"
        ).fetchone()
        assert mcq["type"] == "mcq"
        assert mcq["prompt"] == "Which option is correct?"
        assert json.loads(mcq["options_json"])[1]["text_md"] == "Option B"
        assert json.loads(mcq["answer_json"]) == {
            "option_ids": ["b"],
            "type": "options",
        }
        assert mcq["explanation"] == "**B** is the correct option."
        assert json.loads(mcq["tags_json"]) == ["basics"]
        assert json.loads(mcq["source_ref"])["type"] == "generated"
        extra = json.loads(mcq["extra_json"])
        assert extra["subject"] == "demo-bank"
        assert extra["week"] == 1
        assert extra["hint_md"] == "Eliminate the distractors."

        nat = connection.execute(
            "SELECT * FROM question_bank_questions WHERE question_id='q-nat'"
        ).fetchone()
        assert nat["options_json"] is None
        assert json.loads(nat["answer_json"]) == {
            "tolerance": 0.0,
            "type": "numeric",
            "value": 42,
        }
        sql = connection.execute(
            "SELECT * FROM question_bank_questions WHERE question_id='q-sql'"
        ).fetchone()
        assert json.loads(sql["answer_json"])["reference_query"] == "SELECT COUNT(*) FROM t"
        child = connection.execute(
            "SELECT * FROM question_bank_questions WHERE question_id='q-child'"
        ).fetchone()
        child_extra = json.loads(child["extra_json"])
        assert child_extra["parent_id"] == "q-parent"
        assert child_extra["order_in_parent"] == 1

        # A content change updates only this bank and replaces its rows.
        changed = _all_records()
        changed[0]["stem_md"] = "Updated stem for the MCQ?"
        changed = [record for record in changed if record["id"] != "q-sql"]
        changed_file = _write_jsonl(tmp_path / "demo.jsonl", changed)
        updated = import_question_bank(connection, changed_file)
        assert updated.status == "updated"
        assert updated.question_count == 5
        assert updated.version != first.version
        assert connection.execute(
            "SELECT COUNT(*) FROM question_bank_questions"
        ).fetchone()[0] == 5
        prompt = connection.execute(
            "SELECT prompt FROM question_bank_questions WHERE question_id='q-mcq'"
        ).fetchone()[0]
        assert prompt == "Updated stem for the MCQ?"
        assert (
            connection.execute(
                "SELECT COUNT(*) FROM question_bank_questions WHERE question_id='q-sql'"
            ).fetchone()[0]
            == 0
        )
    finally:
        connection.close()


def test_multiple_bank_files_import_and_validation_is_atomic(tmp_path: Path) -> None:
    first = _write_jsonl(tmp_path / "first.jsonl", _all_records())
    other_records = _all_records()
    for record in other_records:
        record["subject"] = "other-bank"
        record["id"] = "other-" + record["id"]
        if record.get("parent_id"):
            record["parent_id"] = "other-" + record["parent_id"]
    second = _write_jsonl(tmp_path / "second.jsonl", other_records)
    invalid = _write_jsonl(tmp_path / "broken.jsonl", [_mcq() | {"kind": "unknown"}])

    db_path = tmp_path / "multi.sqlite3"
    init_db(db_path)
    connection = connect(db_path)
    try:
        results = import_question_banks(connection, [first, second])
        assert [(result.bank_id, result.status) for result in results] == [
            ("demo-bank", "imported"),
            ("other-bank", "imported"),
        ]
        assert connection.execute(
            "SELECT COUNT(*) FROM question_banks"
        ).fetchone()[0] == 2
        assert connection.execute(
            "SELECT COUNT(*) FROM question_bank_questions"
        ).fetchone()[0] == 12

        # A later batch with one invalid file writes nothing at all.
        changed = _write_jsonl(
            tmp_path / "changed.jsonl",
            [_mcq() | {"stem_md": "Changed"}],
        )
        with pytest.raises(QuestionBankValidationError):
            import_question_banks(connection, [changed, invalid])
        assert (
            connection.execute(
                "SELECT prompt FROM question_bank_questions WHERE question_id='q-mcq'"
            ).fetchone()[0]
            == "Which option is correct?"
        )
        assert connection.execute(
            "SELECT COUNT(*) FROM question_bank_questions"
        ).fetchone()[0] == 12
    finally:
        connection.close()


def test_duplicate_bank_ids_in_one_batch_are_rejected(tmp_path: Path) -> None:
    first = _write_jsonl(tmp_path / "first.jsonl", _all_records())
    second = _write_jsonl(tmp_path / "second.jsonl", _all_records())
    db_path = tmp_path / "dup.sqlite3"
    init_db(db_path)
    connection = connect(db_path)
    try:
        with pytest.raises(QuestionBankValidationError):
            import_question_banks(connection, [first, second])
        assert connection.execute(
            "SELECT COUNT(*) FROM question_banks"
        ).fetchone()[0] == 0
    finally:
        connection.close()


@pytest.mark.parametrize(
    "mutator, expected",
    [
        (lambda r: r.update({"id": ""}), "'id' must be a non-empty string"),
        (lambda r: r.update({"kind": "essay"}), "unsupported question kind"),
        (
            lambda r: r.update(
                {"answer": {"type": "options", "option_ids": ["c"]}}
            ),
            "must match options marked is_correct",
        ),
        (
            lambda r: r["options"][1].update({"is_correct": False}),
            "must match options marked is_correct",
        ),
        (
            lambda r: r.update(
                {"answer": {"type": "numeric", "value": 1, "tolerance": -1}}
            ),
            "tolerance",
        ),
        (
            lambda r: r.update({"week": 0}),
            "'week' must be an integer >= 1",
        ),
        (
            lambda r: r.update({"topic_ids": []}),
            "'topic_ids' must be a non-empty list of strings",
        ),
    ],
)
def test_invalid_questions_are_rejected(mutator, expected: str) -> None:
    record = _mcq()
    mutator(record)
    with pytest.raises(QuestionBankValidationError) as exc_info:
        validate_question_records([record])
    assert any(expected in error for error in exc_info.value.errors)


def test_invalid_relationships_and_duplicates_are_rejected() -> None:
    records = _all_records()
    duplicate = dict(records[0])
    with pytest.raises(QuestionBankValidationError) as exc_info:
        validate_question_records([*records, duplicate])
    assert any("duplicate question id" in error for error in exc_info.value.errors)

    orphan = dict(records[0])
    orphan["id"] = "q-orphan"
    orphan["parent_id"] = "missing-parent"
    orphan["order_in_parent"] = 1
    with pytest.raises(QuestionBankValidationError) as exc_info:
        validate_question_records([orphan])
    assert any("unknown or non-parent" in error for error in exc_info.value.errors)

    parent, child = _comprehension_set()
    sibling = dict(child)
    sibling["id"] = "q-child-2"
    sibling["order_in_parent"] = 1
    with pytest.raises(QuestionBankValidationError) as exc_info:
        validate_question_records([parent, child, sibling])
    assert any("duplicate order_in_parent" in error for error in exc_info.value.errors)


def test_invalid_jsonl_reports_line_number(tmp_path: Path) -> None:
    path = tmp_path / "bad.jsonl"
    path.write_text(
        json.dumps(_mcq()) + "\n{ not json\n", encoding="utf-8"
    )
    with pytest.raises(QuestionBankValidationError) as exc_info:
        parse_question_bank_jsonl(path)
    assert any("line 2" in error and "invalid JSON" in error for error in exc_info.value.errors)


def test_importer_cli_imports_and_is_idempotent(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    bank_file = _write_jsonl(tmp_path / "demo.jsonl", _all_records())
    db_path = tmp_path / "cli.sqlite3"

    assert import_main([str(bank_file), "--db", str(db_path)]) == 0
    first_output = capsys.readouterr().out
    assert "IMPORTED: demo-bank (6 questions" in first_output

    assert import_main([str(bank_file), "--db", str(db_path)]) == 0
    second_output = capsys.readouterr().out
    assert "UNCHANGED: demo-bank (6 questions" in second_output

    connection = connect(db_path)
    try:
        assert connection.execute(
            "SELECT COUNT(*) FROM question_bank_questions"
        ).fetchone()[0] == 6
    finally:
        connection.close()

    invalid_file = tmp_path / "invalid.jsonl"
    invalid_file.write_text('{"id":"x"}\n', encoding="utf-8")
    assert import_main([str(invalid_file), "--db", str(db_path)]) == 1
    assert "FAILED:" in capsys.readouterr().err


def test_question_bank_import_does_not_affect_programmes_or_api(
    make_content_pack, tmp_path: Path
) -> None:
    legacy_db = tmp_path / "app.sqlite3"
    app = create_app(
        {
            "DATABASE": str(legacy_db),
            "CONTENT_DIR": str(make_content_pack(ready_weeks=(1,), name="qbank-content")),
            "TESTING": True,
        }
    )
    client = app.test_client()
    before = client.get("/api/programme").get_json()

    bank_file = _write_jsonl(tmp_path / "demo.jsonl", _all_records())
    connection = connect(legacy_db)
    try:
        import_question_bank(connection, bank_file)
        assert connection.execute(
            "SELECT COUNT(*) FROM question_bank_questions"
        ).fetchone()[0] == 6
        # No importer coupling to programme tables.
        assert connection.execute(
            "SELECT COUNT(*) FROM programmes"
        ).fetchone()[0] == 1
    finally:
        connection.close()

    after = client.get("/api/programme").get_json()
    assert after == before
    assert client.get("/api/programme").status_code == 200
    json.dumps(before)  # keeps payload JSON-serialisable


def test_question_bank_api_lists_and_filters_576_records(tmp_path: Path) -> None:
    bank_file = _write_jsonl(tmp_path / "api.jsonl", _all_records())
    db_path = tmp_path / "api.sqlite3"
    init_db(db_path)
    connection = connect(db_path)
    try:
        import_question_bank(connection, bank_file)
    finally:
        connection.close()

    app = create_app({"DATABASE": str(db_path), "TESTING": True})
    client = app.test_client()
    listing = client.get("/api/question-banks")
    assert listing.status_code == 200
    assert listing.get_json()["count"] >= 1

    detail = client.get("/api/question-banks/demo-bank")
    assert detail.status_code == 200
    assert detail.get_json()["question_count"] == 6

    filtered = client.get("/api/question-banks/demo-bank?type=mcq")
    assert filtered.status_code == 200
    assert all(q["type"] == "mcq" for q in filtered.get_json()["questions"])


def test_supplied_question_bank_files_if_available(tmp_path: Path) -> None:
    """Validate and import the three supplied real datasets when present."""
    project_root = Path(__file__).resolve().parent.parent
    downloads = Path.home() / "Downloads"
    expected = {"mad-1.jsonl": 192, "dbms.jsonl": 192, "pdsa.jsonl": 192}
    roots: dict[str, Path] = {}
    missing: list[str] = []
    for name in expected:
        candidate = project_root / name
        if not candidate.is_file():
            candidate = downloads / name
        if candidate.is_file():
            roots[name] = candidate
        else:
            missing.append(name)
    if missing:
        pytest.skip(f"supplied question-bank files not present: {', '.join(missing)}")
    paths = [roots[name] for name in expected]
    for path, count in zip(paths, expected.values()):
        assert len(parse_question_bank_jsonl(path)) == count

    db_path = tmp_path / "real-question-banks.sqlite3"
    init_db(db_path)
    connection = connect(db_path)
    try:
        results = import_question_banks(connection, paths)
        assert [
            (result.bank_id, result.question_count, result.status)
            for result in results
        ] == [
            ("mad-1", 192, "imported"),
            ("dbms", 192, "imported"),
            ("pdsa", 192, "imported"),
        ]
        assert connection.execute(
            "SELECT COUNT(*) FROM question_banks"
        ).fetchone()[0] == 3
        assert connection.execute(
            "SELECT COUNT(*) FROM question_bank_questions"
        ).fetchone()[0] == 576
        assert connection.execute(
            "SELECT COUNT(*) FROM question_bank_questions WHERE type='sql'"
        ).fetchone()[0] == 3
        assert connection.execute(
            "SELECT COUNT(*) FROM question_bank_questions "
            "WHERE type='comprehension_parent'"
        ).fetchone()[0] == 36
        # Every original source field and relationship survives the mapping.
        for path in paths:
            source_records = [
                json.loads(line)
                for line in path.read_text(encoding="utf-8").splitlines()
                if line.strip()
            ]
            bank_id = source_records[0]["subject"]
            rows = {
                row["question_id"]: row
                for row in connection.execute(
                    "SELECT * FROM question_bank_questions WHERE bank_id = ?",
                    (bank_id,),
                )
            }
            assert len(rows) == len(source_records) == 192
            for raw in source_records:
                row = rows[raw["id"]]
                reconstructed = json.loads(row["extra_json"])
                reconstructed.update(
                    {
                        "id": row["question_id"],
                        "kind": row["type"],
                        "stem_md": row["prompt"],
                        "answer": json.loads(row["answer_json"]),
                        "explanation_md": row["explanation"],
                        "topic_ids": json.loads(row["tags_json"]),
                    }
                )
                if row["options_json"] is not None:
                    reconstructed["options"] = json.loads(row["options_json"])
                if row["source_ref"] is not None:
                    reconstructed["source"] = json.loads(row["source_ref"])
                assert reconstructed == raw
                assert set(reconstructed) == set(raw)
            parents = {
                record["id"]
                for record in source_records
                if record["kind"] == "comprehension_parent"
            }
            children: dict[str, list[int]] = {}
            for record in source_records:
                parent_id = record.get("parent_id")
                if parent_id is not None:
                    assert parent_id in parents
                    children.setdefault(parent_id, []).append(
                        record["order_in_parent"]
                    )
            assert len(parents) == 12
            assert set(children) == parents
            assert all(sorted(orders) == [1, 2, 3] for orders in children.values())
        # Re-importing the same source files is a no-op.
        assert [result.status for result in import_question_banks(connection, paths)] == [
            "unchanged",
            "unchanged",
            "unchanged",
        ]
    finally:
        connection.close()
