from pathlib import Path


MIGRATIONS = Path(__file__).resolve().parent.parent / "supabase" / "migrations"


def test_migration_filenames_are_strictly_timestamp_ordered() -> None:
    names = sorted(path.name for path in MIGRATIONS.glob("*.sql"))
    timestamps = [name[:14] for name in names]
    assert timestamps == sorted(timestamps)


def test_cloud_content_migrations_follow_shared_phase_migrations() -> None:
    names = sorted(path.name for path in MIGRATIONS.glob("*.sql"))
    assert names.index("20261226000000_phase6_shared_dashboard.sql") < names.index(
        "20261227000000_cloud_first_learning_content.sql"
    )


def test_cloud_first_migration_sequence_is_complete() -> None:
    expected = (
        "20261227000000_cloud_first_learning_content.sql",
        "20261228000000_cloud_first_question_bank_rpcs.sql",
        "20261229000000_sanitize_question_bank_options.sql",
        "20261230000000_cloud_first_shared_read_and_rpcs.sql",
        "20261230000001_cloud_first_shared_programme_read.sql",
    )
    assert all((MIGRATIONS / name).is_file() for name in expected)
