"""The bundled server of the Windows app: PostgreSQL, migrations and the API.

The Windows shell (desktop/src-tauri) starts this program, frozen with
PyInstaller (see packaging/), like this:

    chemstock-server --data-dir <folder> --pg-bin <PostgreSQL bin folder>
                     --port <port> --exit-on-stdin-close

On every start it:

1. allows only one server per data folder (a lock file);
2. on the first start, writes server.json with a random SECRET_KEY and database
   password, and creates a PostgreSQL cluster in <data-dir>/pgdata;
3. starts PostgreSQL on a free port, reachable from this computer only;
4. creates the database if needed; when a new version must change the
   database, first saves a full backup (pg_dump) in <data-dir>/backups, then
   runs the Alembic migrations;
5. if there is no user yet, creates the owner account "admin" and writes its
   one-time password to initial-password.txt (never to a log);
6. serves the API on 127.0.0.1 until it is asked to stop, then stops PostgreSQL.

The settings reach the API as environment variables, as in every other setup.
For development it also runs as ``python -m chemstock.launcher``.

Progress goes to standard output, one line per step, for the Windows shell's
"getting ready" screen (logs go to standard error and server.log):

    STAGE init       first start: creating the database cluster
    STAGE start      starting PostgreSQL
    STAGE backup     backing up before the database changes
    DETAIL <text>    about the current step (the backup's file name)
    STAGE migrate    changing the database for this version
    STAGE open       the API starts; the window opens next
"""

import argparse
import json
import logging
import os
import secrets
import shutil
import signal
import socket
import subprocess
import sys
import threading
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from logging.handlers import RotatingFileHandler
from pathlib import Path
from types import TracebackType
from typing import IO

log = logging.getLogger("chemstock.launcher")

DB_NAME = "chemstock"
DB_USER = "chemstock"
OWNER_USERNAME = "admin"

CONFIG_FILE = "server.json"
PASSWORD_FILE = "initial-password.txt"
LOCK_FILE = "server.lock"
PGDATA_DIR = "pgdata"
LOG_DIR = "logs"
BACKUP_DIR = "backups"
BACKUPS_KEPT = 10
BACKUP_TIMEOUT_SECONDS = 1800

PG_START_TIMEOUT_SECONDS = 120
PG_STOP_TIMEOUT_SECONDS = 60
PG_LOG_MAX_BYTES = 5_000_000

# Easy to read and type: no 0/o, 1/l/i.
PASSWORD_ALPHABET = "abcdefghjkmnpqrstuvwxyz23456789"


class LauncherError(RuntimeError):
    """A problem that stops the server from starting; the message says why."""


def report(kind: str, text: str) -> None:
    """One progress line for the Windows shell (see the module docstring)."""
    print(f"{kind} {text}", flush=True)


# --- Files in the data folder -------------------------------------------------


@dataclass(frozen=True)
class ServerConfig:
    """Secrets made on the first start and kept in <data-dir>/server.json."""

    secret_key: str
    db_password: str


def write_private_file(path: Path, text: str, encoding: str = "utf-8") -> None:
    """Write a file only this user may read, replacing it in one step."""
    temporary = path.with_name(path.name + ".tmp")
    descriptor = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(descriptor, "w", encoding=encoding) as file:
        file.write(text)
    os.replace(temporary, path)


def load_or_create_config(data_dir: Path) -> ServerConfig:
    """Read server.json, or create it with new random secrets on the first start."""
    path = data_dir / CONFIG_FILE
    if path.exists():
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            return ServerConfig(
                secret_key=data["secret_key"], db_password=data["db_password"]
            )
        except (ValueError, KeyError, TypeError):
            # The contents are secret: the message names the file only.
            raise LauncherError(
                f"{path} is damaged; restore it from a backup."
            ) from None

    config = ServerConfig(
        secret_key=secrets.token_hex(32),  # 64 characters
        db_password=secrets.token_urlsafe(24),
    )
    write_private_file(
        path,
        json.dumps(
            {"secret_key": config.secret_key, "db_password": config.db_password},
            indent=2,
        )
        + "\n",
    )
    return config


def make_initial_password() -> str:
    """A random password like "k7mq-x2pa-9wnd-h4tc" (about 79 bits)."""
    groups = (
        "".join(secrets.choice(PASSWORD_ALPHABET) for _ in range(4)) for _ in range(4)
    )
    return "-".join(groups)


def write_password_file(path: Path, username: str, password: str) -> None:
    """Tell the first user how to log in. UTF-8 with BOM, so Notepad shows Persian."""
    text = (
        "ChemStock - first login / ورود اول\n"
        "\n"
        f"Username / نام کاربری: {username}\n"
        f"Password / رمز عبور: {password}\n"
        "\n"
        "This is the owner account. Change the password after the first login,\n"
        "then delete this file.\n"
        "این حساب مالک برنامه است. بعد از اولین ورود رمز را عوض کنید\n"
        "و این فایل را پاک کنید.\n"
    )
    write_private_file(path, text, encoding="utf-8-sig")


class InstanceLock:
    """Held while the server runs. The OS releases it if the process dies."""

    def __init__(self, path: Path) -> None:
        self.path = path
        self._file: IO[str] | None = None

    def __enter__(self) -> "InstanceLock":
        file = open(self.path, "a+")  # stays open while the lock is held
        try:
            if sys.platform == "win32":
                import msvcrt

                file.seek(0)
                msvcrt.locking(file.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl

                fcntl.flock(file.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            file.close()
            raise LauncherError(
                "ChemStock's server is already running for this data folder."
            ) from None
        self._file = file
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        if self._file is not None:
            self._file.close()  # closing releases the lock
            self._file = None


# --- PostgreSQL ---------------------------------------------------------------


def free_port() -> int:
    """A TCP port on 127.0.0.1 that nothing listens on right now."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


def _tail(path: Path, lines: int = 20) -> str:
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return "(no log file)"
    return "\n".join(text.splitlines()[-lines:])


class Postgres:
    """The cluster in <data-dir>/pgdata, run with the bundled pg_ctl."""

    def __init__(self, bin_dir: Path, data_dir: Path) -> None:
        self.bin_dir = bin_dir
        self.pgdata = data_dir / PGDATA_DIR
        self.log_file = data_dir / LOG_DIR / "postgresql.log"

    def tool(self, name: str) -> str:
        program = self.bin_dir / (name + (".exe" if sys.platform == "win32" else ""))
        if not program.is_file():
            raise LauncherError(f"PostgreSQL program not found: {program}")
        return str(program)

    def _run(self, name: str, *args: str) -> subprocess.CompletedProcess[bytes]:
        return subprocess.run(
            [self.tool(name), *args],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            timeout=PG_START_TIMEOUT_SECONDS,
        )

    def is_initialized(self) -> bool:
        return (self.pgdata / "PG_VERSION").is_file()

    def initialize(self, password: str) -> None:
        """Create the cluster in a temporary folder, then move it into place.

        A cluster cut off half-way (power cut, crash) is thus never mistaken for
        a ready one: the next start simply tries again.
        """
        building = self.pgdata.with_name(PGDATA_DIR + ".new")
        if building.exists():
            shutil.rmtree(building)
        password_file = self.pgdata.with_name("pwfile.tmp")
        write_private_file(password_file, password + "\n")
        try:
            result = self._run(
                "initdb",
                "--pgdata",
                str(building),
                "--username",
                DB_USER,
                f"--pwfile={password_file}",
                "--auth=scram-sha-256",
                "--encoding=UTF8",
                "--no-locale",
            )
        finally:
            password_file.unlink(missing_ok=True)
        if result.returncode != 0:
            output = (result.stdout + result.stderr).decode(errors="replace").strip()
            raise LauncherError(
                f"initdb failed (exit code {result.returncode}):\n{output}"
            )

        with (building / "postgresql.conf").open("a", encoding="utf-8") as conf:
            conf.write(
                "\n# ChemStock: only this computer may connect, over TCP.\n"
                "listen_addresses = '127.0.0.1'\n"
                "unix_socket_directories = ''\n"
            )
        building.rename(self.pgdata)

    def is_running(self) -> bool:
        return (
            self._run("pg_ctl", "status", "--pgdata", str(self.pgdata)).returncode == 0
        )

    def start(self, port: int) -> None:
        if self.is_running():
            # Left over from a session that ended without stopping it.
            log.warning("PostgreSQL was still running; restarting it")
            self.stop()

        self.log_file.parent.mkdir(parents=True, exist_ok=True)
        if self.log_file.exists() and self.log_file.stat().st_size > PG_LOG_MAX_BYTES:
            self.log_file.replace(self.log_file.with_suffix(".log.1"))

        # No pipes here: PostgreSQL keeps running after pg_ctl returns and would
        # hold a pipe open, so this call would never finish. Errors go to the log.
        result = subprocess.run(
            [
                self.tool("pg_ctl"),
                "start",
                "--pgdata",
                str(self.pgdata),
                "--log",
                str(self.log_file),
                "--wait",
                "--timeout",
                str(PG_START_TIMEOUT_SECONDS),
                "-o",
                f"-p {port}",
            ],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        if result.returncode != 0:
            raise LauncherError(
                f"PostgreSQL did not start (exit code {result.returncode}). "
                f"End of {self.log_file}:\n{_tail(self.log_file)}"
            )
        log.info("PostgreSQL is running on 127.0.0.1:%d", port)

    def stop(self) -> None:
        result = self._run(
            "pg_ctl",
            "stop",
            "--pgdata",
            str(self.pgdata),
            "--mode",
            "fast",
            "--wait",
            "--timeout",
            str(PG_STOP_TIMEOUT_SECONDS),
        )
        if result.returncode == 0:
            log.info("PostgreSQL stopped")
        else:
            output = (result.stdout + result.stderr).decode(errors="replace").strip()
            log.warning("pg_ctl stop: %s", output)


# --- The API ------------------------------------------------------------------


def default_migrations_dir() -> Path:
    """Inside the frozen bundle; else the repository or the current folder."""
    if getattr(sys, "frozen", False):
        return Path(sys._MEIPASS) / "migrations"  # type: ignore[attr-defined]
    for base in (Path(__file__).resolve().parents[2], Path.cwd()):
        if (base / "migrations" / "env.py").is_file():
            return base / "migrations"
    return Path.cwd() / "migrations"  # alembic_config() reports it missing


def configure_environment(config: ServerConfig, db_port: int, pg_bin: Path) -> None:
    """Hand the settings to the API through environment variables."""
    os.environ.update(
        {
            "POSTGRES_HOST": "127.0.0.1",
            "POSTGRES_PORT": str(db_port),
            "POSTGRES_USER": DB_USER,
            "POSTGRES_PASSWORD": config.db_password,
            "POSTGRES_DB": DB_NAME,
            "SECRET_KEY": config.secret_key,
        }
    )
    # psycopg's pure-Python fallback looks for libpq on the PATH; the bundled
    # PostgreSQL brings one.
    os.environ["PATH"] = str(pg_bin) + os.pathsep + os.environ.get("PATH", "")
    if sys.platform == "win32":
        os.add_dll_directory(str(pg_bin))

    from chemstock.config import get_settings
    from chemstock.db import get_engine

    get_settings.cache_clear()
    get_engine.cache_clear()


def create_database() -> None:
    from sqlalchemy import create_engine, text

    from chemstock.config import get_settings

    engine = create_engine(
        get_settings().database_url.set(database="postgres"),
        isolation_level="AUTOCOMMIT",
    )
    try:
        with engine.connect() as connection:
            exists = connection.execute(
                text("SELECT 1 FROM pg_database WHERE datname = :name"),
                {"name": DB_NAME},
            ).scalar()
            if not exists:
                log.info("Creating the database")
                connection.execute(text(f'CREATE DATABASE "{DB_NAME}"'))
    finally:
        engine.dispose()

    import psycopg

    log.info("psycopg %s, %s driver", psycopg.__version__, psycopg.pq.__impl__)


def alembic_config(migrations_dir: Path):  # -> alembic.config.Config
    from alembic.config import Config

    if not (migrations_dir / "env.py").is_file():
        raise LauncherError(f"Migrations not found in {migrations_dir}")
    config = Config()
    config.set_main_option("script_location", str(migrations_dir))
    config.set_main_option("path_separator", "os")
    return config


def schema_revisions(migrations_dir: Path) -> tuple[str | None, str]:
    """The database's Alembic revision (None: empty) and this version's head."""
    from alembic.runtime.migration import MigrationContext
    from alembic.script import ScriptDirectory

    from chemstock.db import get_engine

    head = ScriptDirectory.from_config(
        alembic_config(migrations_dir)
    ).get_current_head()
    if head is None:
        raise LauncherError(f"No migrations in {migrations_dir}")
    with get_engine().connect() as connection:
        current = MigrationContext.configure(connection).get_current_revision()
    return current, head


def prune_backups(folder: Path, keep: int = BACKUPS_KEPT) -> None:
    """Keep the newest backups only (their names sort by time)."""
    for old in sorted(folder.glob("chemstock_*.dump"))[:-keep]:
        old.unlink()


def backup_database(
    data_dir: Path, postgres: Postgres, port: int, password: str, revision: str
) -> Path:
    """Save the whole database with pg_dump; pg_restore can bring it back."""
    folder = data_dir / BACKUP_DIR
    folder.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y-%m-%d_%H%M%S")
    target = folder / f"chemstock_{stamp}_{revision}.dump"
    partial = target.with_suffix(".partial")
    result = subprocess.run(
        [
            postgres.tool("pg_dump"),
            "--host",
            "127.0.0.1",
            "--port",
            str(port),
            "--username",
            DB_USER,
            "--format",
            "custom",
            "--file",
            str(partial),
            DB_NAME,
        ],
        env={**os.environ, "PGPASSWORD": password},
        stdin=subprocess.DEVNULL,
        capture_output=True,
        timeout=BACKUP_TIMEOUT_SECONDS,
    )
    if result.returncode != 0:
        partial.unlink(missing_ok=True)
        output = (result.stdout + result.stderr).decode(errors="replace").strip()
        raise LauncherError(
            "The backup before updating the database failed, so the database "
            f"was not changed. pg_dump said:\n{output}"
        )
    partial.rename(target)
    prune_backups(folder)
    log.info("Backed up the database to %s", target)
    return target


def update_schema(
    data_dir: Path,
    migrations_dir: Path,
    postgres: Postgres,
    port: int,
    password: str,
) -> None:
    """Run the migrations this version needs, after a backup of the old data."""
    from alembic import command

    current, head = schema_revisions(migrations_dir)
    if current == head:
        return
    if current is not None:  # an existing database: keep a copy first
        report("STAGE", "backup")
        backup = backup_database(data_dir, postgres, port, password, current)
        report("DETAIL", f"{BACKUP_DIR}\\{backup.name}")
    report("STAGE", "migrate")
    log.info("Updating the database from %s to %s", current or "empty", head)
    command.upgrade(alembic_config(migrations_dir), "head")


def ensure_owner(data_dir: Path) -> None:
    """On a database without users, create the owner and write its password file."""
    from sqlalchemy import func, select
    from sqlalchemy.orm import Session

    from chemstock.db import get_engine
    from chemstock.models import User
    from chemstock.roles import Role
    from chemstock.users import create_user, set_owner

    with Session(get_engine()) as session:
        if session.scalar(select(func.count()).select_from(User)):
            return
        password = make_initial_password()
        password_file = data_dir / PASSWORD_FILE
        # The file comes first: a user whose password nobody knows is no use.
        write_password_file(password_file, OWNER_USERNAME, password)
        try:
            create_user(session, OWNER_USERNAME, password, Role.ADMIN)
            set_owner(session, OWNER_USERNAME)
        except Exception:
            password_file.unlink(missing_ok=True)
            raise
    log.info("Created the owner account; its password is in %s", password_file)


def _stop_when_stdin_closes(server: object) -> None:
    """The Windows shell keeps our stdin open while it runs.

    End of input (the app closed or crashed) or a "shutdown" line stops the
    server, so PostgreSQL is always shut down cleanly.
    """
    if sys.stdin is None:
        return
    for line in sys.stdin:
        if line.strip() == "shutdown":
            break
    log.info("The desktop app asked the server to stop")
    server.should_exit = True  # type: ignore[attr-defined]


def serve(port: int, exit_on_stdin_close: bool) -> None:
    import uvicorn

    from chemstock.main import app

    server = uvicorn.Server(
        uvicorn.Config(
            app, host="127.0.0.1", port=port, log_config=None, access_log=False
        )
    )
    if exit_on_stdin_close:
        threading.Thread(
            target=_stop_when_stdin_closes, args=(server,), daemon=True
        ).start()
    # uvicorn shuts down on Ctrl+C or SIGTERM, then raises the same signal again
    # with the handler it found. Without these handlers that would end the
    # process before run() can stop PostgreSQL.
    for name in ("SIGINT", "SIGTERM"):
        signal.signal(getattr(signal, name), lambda *_: None)
    log.info("Serving the API on http://127.0.0.1:%d", port)
    server.run()


# --- Start-up -----------------------------------------------------------------


def plain_path(value: str) -> Path:
    r"""Turn Windows' long form \\?\C:\... into C:\...; PostgreSQL rejects it."""
    if value.startswith("\\\\?\\") and not value.startswith("\\\\?\\UNC\\"):
        value = value[4:]
    return Path(value).absolute()


def setup_logging(log_dir: Path) -> None:
    log_dir.mkdir(parents=True, exist_ok=True)
    formatter = logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s")
    file_handler = RotatingFileHandler(
        log_dir / "server.log", maxBytes=1_000_000, backupCount=3, encoding="utf-8"
    )
    file_handler.setFormatter(formatter)
    root = logging.getLogger()
    root.setLevel(logging.INFO)
    root.addHandler(file_handler)
    logging.getLogger("alembic.runtime.plugins").setLevel(logging.WARNING)
    if sys.stderr is not None:
        if hasattr(sys.stderr, "reconfigure"):
            # A Windows console may not know every character of a folder name.
            sys.stderr.reconfigure(errors="backslashreplace")
        console = logging.StreamHandler()
        console.setFormatter(formatter)
        root.addHandler(console)


def parse_args(argv: Sequence[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="chemstock-server",
        description="Run ChemStock's API with its own PostgreSQL (the Windows app).",
    )
    parser.add_argument("--data-dir", required=True, help="where data and logs live")
    parser.add_argument(
        "--pg-bin", required=True, help="PostgreSQL's bin folder (pg_ctl, initdb)"
    )
    parser.add_argument(
        "--port", type=int, default=0, help="API port on 127.0.0.1 (0: any free port)"
    )
    parser.add_argument(
        "--migrations-dir", help="Alembic migrations (default: inside the bundle)"
    )
    parser.add_argument(
        "--exit-on-stdin-close",
        action="store_true",
        help="stop when standard input closes (used by the Windows shell)",
    )
    return parser.parse_args(argv)


def run(args: argparse.Namespace, data_dir: Path) -> None:
    pg_bin = plain_path(args.pg_bin)
    migrations_dir = (
        plain_path(args.migrations_dir)
        if args.migrations_dir
        else default_migrations_dir()
    )
    config = load_or_create_config(data_dir)
    postgres = Postgres(pg_bin, data_dir)
    if not postgres.is_initialized():
        report("STAGE", "init")
        log.info("First start: creating the database cluster in %s", postgres.pgdata)
        postgres.initialize(config.db_password)

    report("STAGE", "start")
    db_port = free_port()
    postgres.start(db_port)
    try:
        configure_environment(config, db_port, pg_bin)
        create_database()
        update_schema(data_dir, migrations_dir, postgres, db_port, config.db_password)
        ensure_owner(data_dir)
        report("STAGE", "open")
        serve(args.port or free_port(), args.exit_on_stdin_close)
    finally:
        postgres.stop()


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(argv)
    data_dir = plain_path(args.data_dir)
    data_dir.mkdir(parents=True, exist_ok=True)
    setup_logging(data_dir / LOG_DIR)
    try:
        with InstanceLock(data_dir / LOCK_FILE):
            run(args, data_dir)
    except LauncherError as error:
        log.error("%s", error)
        return 1
    except Exception:
        log.exception("The server stopped because of an unexpected error")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
