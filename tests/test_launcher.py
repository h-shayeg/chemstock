"""The bundled server of the Windows app (chemstock.launcher).

The last test starts the real thing (PostgreSQL, migrations, API) through
packaging/smoke_test.py. It needs PostgreSQL's programs (initdb, pg_ctl): set
CHEMSTOCK_PG_BIN to their folder, as CI does, or the test is skipped.
"""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from chemstock import launcher
from chemstock.config import MIN_SECRET_KEY_LENGTH, get_settings
from chemstock.db import get_engine
from chemstock.users import validate_password

ROOT = Path(__file__).resolve().parent.parent


def test_first_start_creates_random_secrets(tmp_path: Path) -> None:
    config = launcher.load_or_create_config(tmp_path)

    assert len(config.secret_key) >= MIN_SECRET_KEY_LENGTH
    assert len(config.db_password) >= 24
    (tmp_path / "other").mkdir()
    other = launcher.load_or_create_config(tmp_path / "other")
    assert other.secret_key != config.secret_key


def test_later_starts_reuse_the_same_secrets(tmp_path: Path) -> None:
    first = launcher.load_or_create_config(tmp_path)

    assert launcher.load_or_create_config(tmp_path) == first
    saved = json.loads((tmp_path / launcher.CONFIG_FILE).read_text(encoding="utf-8"))
    assert saved == {"secret_key": first.secret_key, "db_password": first.db_password}


def test_damaged_config_is_reported_without_its_contents(tmp_path: Path) -> None:
    (tmp_path / launcher.CONFIG_FILE).write_text('{"secret_key": "s3cr3t-value"')

    with pytest.raises(launcher.LauncherError) as error:
        launcher.load_or_create_config(tmp_path)

    assert "damaged" in str(error.value)
    assert "s3cr3t-value" not in str(error.value)


def test_initial_password_is_easy_to_type_and_valid() -> None:
    password = launcher.make_initial_password()

    groups = password.split("-")
    assert [len(group) for group in groups] == [4, 4, 4, 4]
    assert set("".join(groups)) <= set(launcher.PASSWORD_ALPHABET)
    validate_password(password)  # raises if too short for the API's rules
    assert launcher.make_initial_password() != password


def test_password_file_names_the_account_in_english_and_persian(tmp_path: Path) -> None:
    path = tmp_path / launcher.PASSWORD_FILE

    launcher.write_password_file(path, "admin", "abcd-efgh-jkmn-pqrs")

    raw = path.read_bytes()
    assert raw.startswith(b"\xef\xbb\xbf")  # BOM, so Notepad shows Persian
    text = raw.decode("utf-8-sig")
    assert "Username / نام کاربری: admin" in text
    assert "Password / رمز عبور: abcd-efgh-jkmn-pqrs" in text


def test_only_one_server_per_data_folder(tmp_path: Path) -> None:
    lock_file = tmp_path / launcher.LOCK_FILE

    with launcher.InstanceLock(lock_file):
        with pytest.raises(launcher.LauncherError, match="already running"):
            with launcher.InstanceLock(lock_file):
                pass
    with launcher.InstanceLock(lock_file):  # free again once released
        pass


def test_windows_long_paths_are_made_plain() -> None:
    plain = launcher.plain_path("\\\\?\\C:\\Users\\Ali\\AppData")

    assert not str(plain).startswith("\\\\?\\")
    assert str(plain).endswith("AppData")


def test_free_port_is_a_usable_port_number() -> None:
    assert 1024 <= launcher.free_port() <= 65535


def test_missing_postgresql_program_is_named(tmp_path: Path) -> None:
    postgres = launcher.Postgres(tmp_path / "no-such-bin", tmp_path)

    with pytest.raises(launcher.LauncherError, match="initdb"):
        postgres.tool("initdb")


def test_migrations_are_found_from_the_repository() -> None:
    assert (launcher.default_migrations_dir() / "env.py").is_file()


def test_progress_lines_for_the_windows_shell(capsys: pytest.CaptureFixture) -> None:
    launcher.report("STAGE", "backup")
    launcher.report("DETAIL", "backups\\chemstock_x.dump")

    assert capsys.readouterr().out == (
        "STAGE backup\nDETAIL backups\\chemstock_x.dump\n"
    )


def test_only_the_newest_backups_are_kept(tmp_path: Path) -> None:
    names = [f"chemstock_2026-12-{day:02d}_120000_abc.dump" for day in range(1, 14)]
    for name in names:
        (tmp_path / name).write_bytes(b"x")
    (tmp_path / "notes.txt").write_text("not a backup")

    launcher.prune_backups(tmp_path, keep=10)

    kept = sorted(path.name for path in tmp_path.glob("chemstock_*.dump"))
    assert kept == names[-10:]
    assert (tmp_path / "notes.txt").exists()


needs_postgres_programs = pytest.mark.skipif(
    not os.environ.get("CHEMSTOCK_PG_BIN"),
    reason="set CHEMSTOCK_PG_BIN to PostgreSQL's bin folder to run this test",
)


@needs_postgres_programs
def test_backup_comes_before_the_database_changes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture
) -> None:
    """An older database is saved with pg_dump, then brought up to date."""
    from alembic import command
    from alembic.script import ScriptDirectory

    password = "only-for-this-test"
    postgres = launcher.Postgres(Path(os.environ["CHEMSTOCK_PG_BIN"]), tmp_path)
    postgres.initialize(password)
    port = launcher.free_port()
    postgres.start(port)
    try:
        for name, value in {
            "POSTGRES_HOST": "127.0.0.1",
            "POSTGRES_PORT": str(port),
            "POSTGRES_USER": launcher.DB_USER,
            "POSTGRES_PASSWORD": password,
            "POSTGRES_DB": launcher.DB_NAME,
            "SECRET_KEY": "k" * MIN_SECRET_KEY_LENGTH,
        }.items():
            monkeypatch.setenv(name, value)
        get_settings.cache_clear()
        get_engine.cache_clear()
        launcher.create_database()
        migrations = launcher.default_migrations_dir()
        config = launcher.alembic_config(migrations)
        script = ScriptDirectory.from_config(config)
        head = script.get_current_head()
        previous = script.get_revision(head).down_revision
        command.upgrade(config, previous)  # the database of an older version
        capsys.readouterr()

        launcher.update_schema(tmp_path, migrations, postgres, port, password)

        out = capsys.readouterr().out
        assert out.index("STAGE backup") < out.index("STAGE migrate")
        backups = list((tmp_path / launcher.BACKUP_DIR).glob("chemstock_*.dump"))
        assert len(backups) == 1
        assert previous in backups[0].name
        assert f"DETAIL backups\\{backups[0].name}" in out
        assert launcher.schema_revisions(migrations) == (head, head)
        listing = subprocess.run(
            [postgres.tool("pg_restore"), "--list", str(backups[0])],
            capture_output=True,
            check=True,
        )
        assert b"alembic_version" in listing.stdout

        launcher.update_schema(tmp_path, migrations, postgres, port, password)

        assert capsys.readouterr().out == ""  # up to date: no backup, no step
        assert len(list((tmp_path / launcher.BACKUP_DIR).iterdir())) == 1
    finally:
        get_engine().dispose()
        get_settings.cache_clear()
        get_engine.cache_clear()
        postgres.stop()


@needs_postgres_programs
def test_bundled_server_end_to_end() -> None:
    """First start, login, CORS, clean stop and second start, for real."""
    result = subprocess.run(
        [
            sys.executable,
            str(ROOT / "packaging" / "smoke_test.py"),
            "--pg-bin",
            os.environ["CHEMSTOCK_PG_BIN"],
        ],
        capture_output=True,
        text=True,
        timeout=600,
    )

    assert result.returncode == 0, result.stdout[-3000:] + result.stderr[-3000:]


@needs_postgres_programs
@pytest.mark.skipif(
    sys.platform == "win32", reason="SIGTERM cannot be caught on Windows"
)
def test_sigterm_still_stops_postgresql(tmp_path: Path) -> None:
    """Ctrl+C or a service manager's SIGTERM ends the server cleanly too."""
    import signal

    sys.path.insert(0, str(ROOT / "packaging"))
    import smoke_test

    data_dir = tmp_path / "data"
    server = smoke_test.start_server(
        [sys.executable, "-m", "chemstock.launcher"],
        data_dir,
        Path(os.environ["CHEMSTOCK_PG_BIN"]),
    )
    server.process.send_signal(signal.SIGTERM)

    assert server.process.wait(timeout=90) == 0
    assert not (data_dir / "pgdata" / "postmaster.pid").exists()
