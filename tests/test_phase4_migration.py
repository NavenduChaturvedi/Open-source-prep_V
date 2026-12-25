"""Static checks for the additive Phase 4 device migration.

The database-level proof lives in ``supabase/tests/phase4_devices_test.sql``
(and was run against a temporary PostgreSQL 18 cluster).  These fast checks
keep the migration's security shape from regressing in normal test runs.
"""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MIGRATIONS = ROOT / "supabase" / "migrations"
PHASE3 = MIGRATIONS / "20261224000000_phase3_shared_learning_foundation.sql"
PHASE4 = MIGRATIONS / "20261225000000_phase4_devices.sql"
SQL_TEST = ROOT / "supabase" / "tests" / "phase4_devices_test.sql"


def _compact(text: str) -> str:
    return re.sub(r"\s+", " ", text.lower()).strip()


def test_phase4_migration_is_ordered_and_additive() -> None:
    names = sorted(path.name for path in MIGRATIONS.glob("*.sql"))
    assert names.index(PHASE3.name) < names.index(PHASE4.name)

    phase3 = _compact(PHASE3.read_text(encoding="utf-8"))
    phase4 = _compact(PHASE4.read_text(encoding="utf-8"))
    assert "create table public.devices" not in phase3
    assert "register_device" not in phase3
    assert "create table public.devices (" in phase4
    assert "alter table public.devices enable row level security;" in phase4
    for forbidden in (
        "drop table",
        "drop function",
        "drop schema",
        "truncate",
        "alter table public.profiles",
        "alter table public.learning_connections",
        "alter table public.programmes",
        "alter table public.programme_visibility",
        "alter table public.activity_events",
    ):
        assert forbidden not in phase4


def test_phase4_devices_schema_and_single_primary_rule() -> None:
    sql = _compact(PHASE4.read_text(encoding="utf-8"))
    expected_fragments = (
        "id uuid primary key",
        "user_id uuid not null default auth.uid() references auth.users(id) on delete cascade",
        "name text not null",
        "platform text not null default 'windows'",
        "client_version text",
        "is_primary boolean not null default false",
        "created_at timestamptz not null default now()",
        "last_seen_at timestamptz",
        "revoked_at timestamptz",
        "replaced_by uuid references public.devices(id)",
        "replaces_device_id uuid references public.devices(id)",
        "replacement_requested_at timestamptz",
        "outbox_drained_at timestamptz",
        "replacement_confirmed_at timestamptz",
        "create unique index devices_one_primary_idx on public.devices (user_id) "
        "where is_primary and revoked_at is null;",
    )
    for fragment in expected_fragments:
        assert fragment in sql, fragment

    assert (
        "create policy devices_select_own on public.devices for select to "
        "authenticated using (user_id = (select auth.uid()));" in sql
    )
    policies = re.findall(r"create policy\s+([a-z0-9_]+)", sql)
    assert policies == ["devices_select_own"]


def test_phase4_rpc_privileges_and_search_path_are_locked_down() -> None:
    sql = _compact(PHASE4.read_text(encoding="utf-8"))
    assert sql.count("language plpgsql security definer") == 1
    assert sql.count("language sql security invoker") == 1
    assert sql.count("set search_path = ''") == 2
    assert (
        "create function private.register_device("
        in sql
        and "create function public.register_device(" in sql
    )
    for fragment in (
        "revoke all on table public.devices from public, anon, authenticated;",
        "grant select on table public.devices to authenticated;",
        "revoke all on function private.register_device(uuid, text, text, text) "
        "from public, anon, authenticated;",
        "grant execute on function private.register_device(uuid, text, text, text) "
        "to authenticated;",
        "revoke all on function public.register_device(uuid, text, text, text) "
        "from public, anon, authenticated;",
        "grant execute on function public.register_device(uuid, text, text, text) "
        "to authenticated;",
    ):
        assert fragment in sql, fragment

    # No direct mutation grants exist on the exposed devices table.
    assert not re.search(
        r"grant\s+(?:insert|update|delete|all)[^;]*on table public\.devices",
        sql,
    )
    # No privileged or operator secret material belongs in a migration.
    for forbidden in (
        "service_role",
        "sb_secret_",
        "supabase_access_token",
        "supabase_service_role_key",
        "supabase_db_url",
        "postgresql://",
        "password",
    ):
        assert forbidden not in sql

    # The database security test exists and exercises both roles.
    test_sql = _compact(SQL_TEST.read_text(encoding="utf-8"))
    assert "begin;" in test_sql and "rollback;" in test_sql
    assert "set local role authenticated;" in test_sql
    assert "set local role anon;" in test_sql
    assert "devices_one_primary_idx" in test_sql
    assert "register_device" in test_sql
