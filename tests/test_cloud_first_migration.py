from __future__ import annotations

from pathlib import Path


MIGRATION = (
    Path(__file__).resolve().parent.parent
    / "supabase"
    / "migrations"
    / "20261227000000_cloud_first_learning_content.sql"
)


def _sql() -> str:
    return MIGRATION.read_text(encoding="utf-8").lower()


def test_cloud_first_schema_has_explicit_ownership_for_every_private_resource() -> None:
    sql = _sql()
    for table in (
        "programme_weeks",
        "activities",
        "curriculum_quizzes",
        "curriculum_quiz_questions",
        "question_banks",
        "question_bank_questions",
        "activity_progress",
        "curriculum_quiz_attempts",
        "question_bank_attempts",
        "notes",
    ):
        marker = f"create table public.{table} ("
        start = sql.index(marker)
        definition = sql[start : sql.find(");", start) + 2]
        assert "owner_id uuid not null references auth.users(id)" in definition


def test_cloud_first_schema_uses_rls_and_does_not_expose_answer_keys() -> None:
    sql = _sql()
    for table in (
        "programme_weeks",
        "activities",
        "curriculum_quizzes",
        "curriculum_quiz_questions",
        "question_banks",
        "question_bank_questions",
        "activity_progress",
        "curriculum_quiz_attempts",
        "question_bank_attempts",
        "notes",
    ):
        assert f"alter table public.{table} enable row level security;" in sql

    assert "revoke all on public.curriculum_quiz_questions from public, anon, authenticated;" in sql
    assert "revoke all on public.question_bank_questions from public, anon, authenticated;" in sql
    assert "owner_id = (select auth.uid())" in sql


def test_cloud_first_schema_preserves_separate_attempt_types() -> None:
    sql = _sql()
    assert "create table public.curriculum_quiz_attempts" in sql
    assert "create table public.question_bank_attempts" in sql
    assert "mode text not null check (mode in ('practice', 'test'))" in sql


def test_signed_in_learners_can_discover_shared_curriculum_programmes() -> None:
    shared_read = (
        MIGRATION.parent / "20261230000000_cloud_first_shared_read_and_rpcs.sql"
    ).read_text(encoding="utf-8").lower()
    assert "create policy activities_select_shared" in shared_read
    assert "create policy curriculum_quizzes_select_shared" in shared_read
    programme_read = (
        MIGRATION.parent / "20261230000001_cloud_first_shared_programme_read.sql"
    ).read_text(encoding="utf-8").lower()
    assert "create policy programmes_select_shared" in programme_read
    assert "on public.programmes for select" in programme_read
    assert "to authenticated" in programme_read
    assert "using (true)" in programme_read
    assert "revoke all on table public.programmes from public, anon;" in programme_read
    assert "grant select on table public.programmes to authenticated;" in programme_read


def test_question_bank_rpcs_are_owner_checked_and_hide_answer_keys() -> None:
    rpc_sql = (
        MIGRATION.parent / "20261228000000_cloud_first_question_bank_rpcs.sql"
    ).read_text(encoding="utf-8").lower()
    assert "create or replace function public.get_owned_question_bank" in rpc_sql
    assert "create or replace function public.submit_question_bank_attempt" in rpc_sql
    assert "v_uid uuid := auth.uid()" in rpc_sql
    assert "where id = p_bank_id and owner_id = v_uid" in rpc_sql
    assert "revoke all on public.question_bank_questions from public, anon, authenticated;" in _sql()
    assert "'answer', q.answer" not in rpc_sql


def test_question_bank_options_are_sanitized_before_browser_read() -> None:
    sql = (
        MIGRATION.parent / "20261229000000_sanitize_question_bank_options.sql"
    ).read_text(encoding="utf-8").lower()
    assert "private.sanitize_question_bank_options(q.options)" in sql
    assert "'is_correct'" not in sql
