from pathlib import Path


MIGRATION = (
    Path(__file__).resolve().parents[1]
    / "supabase"
    / "migrations"
    / "20261226000000_phase6_shared_dashboard.sql"
)


def test_phase6_dashboard_migration_adds_least_privilege_rpc_contract() -> None:
    sql = MIGRATION.read_text(encoding="utf-8")
    assert "create function private.get_shared_dashboard(p_connection_id uuid default null)" in sql
    assert "create function public.get_shared_dashboard(p_connection_id uuid default null)" in sql
    assert "security definer" in sql
    assert "security invoker" in sql
    assert "c.revoked_at is null" in sql
    assert "c.user_a_consented_at is not null" in sql
    assert "c.user_b_consented_at is not null" in sql
    assert "pv.shared" in sql


def test_phase6_dashboard_resolves_state_and_does_not_expose_raw_records() -> None:
    sql = MIGRATION.read_text(encoding="utf-8")
    assert "e.revision desc, e.occurred_at desc, e.id desc" in sql
    assert "e.event_type = 'quiz_attempt_recorded'" in sql
    assert "e.estimated_minutes > 0" in sql
    assert "at time zone lm.timezone" in sql
    assert "limit 50" in sql
    assert "select ae.id" in sql
    assert "from public.activity_events ae" in sql


def test_phase6_dashboard_grants_only_authenticated_execute() -> None:
    sql = MIGRATION.read_text(encoding="utf-8")
    assert "revoke all on function private.get_shared_dashboard(uuid)" in sql
    assert "grant execute on function private.get_shared_dashboard(uuid) to authenticated" in sql
    assert "revoke all on function public.get_shared_dashboard(uuid)" in sql
    assert "grant execute on function public.get_shared_dashboard(uuid) to authenticated" in sql
