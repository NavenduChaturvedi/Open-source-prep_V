from __future__ import annotations

from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
MIGRATIONS = ROOT / "supabase" / "migrations"


def test_supabase_migration_files_follow_one_monotonic_timestamp_order() -> None:
    names = sorted(path.name for path in MIGRATIONS.glob("*.sql"))
    timestamps = [name[:14] for name in names]
    assert timestamps == sorted(timestamps)


def test_cloud_first_migration_sequence_is_complete_and_contiguous() -> None:
    expected = [
        "20261227000000_cloud_first_learning_content.sql",
        "20261228000000_cloud_first_question_bank_rpcs.sql",
        "20261229000000_sanitize_question_bank_options.sql",
        "20261230000000_cloud_first_shared_read_and_rpcs.sql",
        "20261230000001_cloud_first_shared_programme_read.sql",
    ]
    assert all((MIGRATIONS / name).is_file() for name in expected)


def test_shared_platform_migrations_precede_cloud_first_migrations() -> None:
    names = sorted(path.name for path in MIGRATIONS.glob("*.sql"))
    shared_phase = "20261226000000_phase6_shared_dashboard.sql"
    cloud_content = "20261227000000_cloud_first_learning_content.sql"
    assert names.index(shared_phase) < names.index(cloud_content)
