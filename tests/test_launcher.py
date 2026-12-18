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
from chemstock.config import MIN_SECRET_KEY_LENGTH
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


@pytest.mark.skipif(
    not os.environ.get("CHEMSTOCK_PG_BIN"),
    reason="set CHEMSTOCK_PG_BIN to PostgreSQL's bin folder to run this test",
)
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
