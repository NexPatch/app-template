"""Migrations. The tests that need Postgres run only with TEST_DATABASE_URL."""

import pytest

from app import db, platform


def _files(tmp_path, *names):
    for name in names:
        (tmp_path / name).write_text("SELECT 1;")
    return tmp_path


def test_files_in_order(tmp_path):
    _files(tmp_path, "0002_b.sql", "0001_a.sql", "0010_c.sql")
    (tmp_path / "notes.txt").write_text("not a migration")
    assert [p.name for p in db.migration_files(tmp_path)] == [
        "0001_a.sql",
        "0002_b.sql",
        "0010_c.sql",
    ]


def test_no_folder(tmp_path):
    assert db.migration_files(tmp_path / "missing") == []


def test_bad_names(tmp_path):
    _files(tmp_path, "1_a.sql")
    with pytest.raises(db.MigrationError, match="0001_what.sql"):
        db.migration_files(tmp_path)


def test_duplicate_numbers(tmp_path):
    _files(tmp_path, "0001_a.sql", "0001_b.sql")
    with pytest.raises(db.MigrationError, match="share a number"):
        db.migration_files(tmp_path)


def test_pending(tmp_path):
    files = db.migration_files(_files(tmp_path, "0001_a.sql", "0002_b.sql"))
    assert [p.name for p in db.pending({"0001_a.sql"}, files)] == ["0002_b.sql"]


def test_the_repositorys_migrations_are_named_well():
    db.migration_files()


def test_migrate_applies_each_file_once(database_url, tmp_path):
    folder = tmp_path / "migrations"
    folder.mkdir()
    (folder / "0001_things.sql").write_text(
        "CREATE TABLE test_things (id bigserial PRIMARY KEY, label text NOT NULL);"
    )
    with platform.connect() as conn:
        _forget(conn, "test_things", "0001_things.sql", "0002_more.sql")
        assert db.migrate(conn, folder) == ["0001_things.sql"]
        assert db.migrate(conn, folder) == []
        (folder / "0002_more.sql").write_text("INSERT INTO test_things (label) VALUES ('x');")
        assert db.migrate(conn, folder) == ["0002_more.sql"]
        assert conn.execute("SELECT count(*) FROM test_things").fetchone()[0] == 1
        _forget(conn, "test_things", "0001_things.sql", "0002_more.sql")


def test_a_failing_migration_applies_nothing(database_url, tmp_path):
    folder = tmp_path / "migrations"
    folder.mkdir()
    (folder / "0001_ok.sql").write_text("CREATE TABLE test_rolled_back (id int);")
    (folder / "0002_broken.sql").write_text("THIS IS NOT SQL;")
    with platform.connect() as conn:
        with pytest.raises(Exception):  # noqa: B017 - psycopg's syntax error
            db.migrate(conn, folder)
        conn.rollback()
        exists = conn.execute("SELECT to_regclass('test_rolled_back')").fetchone()[0]
        assert exists is None


def _forget(conn, table: str, *names: str) -> None:
    """Undo a test's migrations, so the test can run again on the same database."""
    conn.execute(f"DROP TABLE IF EXISTS {table}")
    conn.execute(
        "CREATE TABLE IF NOT EXISTS schema_migrations"
        " (name text PRIMARY KEY, applied_at timestamptz NOT NULL DEFAULT now())"
    )
    conn.execute("DELETE FROM schema_migrations WHERE name = ANY(%s)", (list(names),))
