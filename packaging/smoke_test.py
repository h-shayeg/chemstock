"""Smoke test of the bundled server: first start, login, clean stop, second start.

It runs the real program with a fresh data folder and checks what a user would
notice: the API answers, the first-login password works, the Windows app's
origin passes CORS, no secret reaches a log, and PostgreSQL stops with the
server. Standard library only, so it can test the frozen program anywhere.

    # the frozen server (CI, Windows):
    python packaging/smoke_test.py \
        --server packaging/build/server/chemstock-server.exe \
        --pg-bin packaging/build/postgres/bin
    # the source code (Linux, with PostgreSQL's programs installed):
    python packaging/smoke_test.py --pg-bin /usr/lib/postgresql/17/bin
"""

import argparse
import json
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from pathlib import Path

TAURI_ORIGIN = "http://tauri.localhost"
START_TIMEOUT_SECONDS = 180
STOP_TIMEOUT_SECONDS = 90

# Never send requests to 127.0.0.1 through a proxy from the environment.
_opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))


class SmokeTestError(AssertionError):
    pass


def free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


def http(
    method: str,
    url: str,
    *,
    data: bytes | None = None,
    headers: dict[str, str] | None = None,
) -> tuple[int, dict[str, str], bytes]:
    request = urllib.request.Request(
        url, data=data, method=method, headers=headers or {}
    )
    try:
        with _opener.open(request, timeout=10) as response:
            return response.status, dict(response.headers), response.read()
    except urllib.error.HTTPError as error:
        return error.code, dict(error.headers), error.read()


class Server:
    """The running server, and the progress lines it printed ("STAGE ...")."""

    def __init__(self, process: subprocess.Popen, base: str, lines: list[str]):
        self.process, self.base, self.lines = process, base, lines
        self.reader: threading.Thread | None = None

    def stages(self) -> list[str]:
        return [line.split()[1] for line in self.lines if line.startswith("STAGE ")]


def _read_progress(stream, lines: list[str]) -> None:
    for raw in stream:
        line = raw.decode(errors="replace").rstrip()
        lines.append(line)
        print(line, flush=True)


def start_server(command: list[str], data_dir: Path, pg_bin: Path) -> Server:
    port = free_port()
    process = subprocess.Popen(
        [
            *command,
            "--data-dir",
            str(data_dir),
            "--pg-bin",
            str(pg_bin),
            "--port",
            str(port),
            "--exit-on-stdin-close",
        ],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
    )
    lines: list[str] = []
    reader = threading.Thread(target=_read_progress, args=(process.stdout, lines))
    reader.start()
    base = f"http://127.0.0.1:{port}"
    deadline = time.monotonic() + START_TIMEOUT_SECONDS
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise SmokeTestError(
                f"the server exited early with code {process.returncode}"
            )
        try:
            status, _, _ = http("GET", base + "/health")
            if status == 200:
                server = Server(process, base, lines)
                server.reader = reader
                return server
        except OSError:
            pass
        time.sleep(0.5)
    process.kill()
    raise SmokeTestError(f"the server did not answer within {START_TIMEOUT_SECONDS} s")


def stop_server(server: Server, data_dir: Path) -> None:
    process = server.process
    assert process.stdin is not None
    process.stdin.close()  # what the Windows shell does when it closes
    try:
        code = process.wait(timeout=STOP_TIMEOUT_SECONDS)
    except subprocess.TimeoutExpired:
        process.kill()
        raise SmokeTestError("the server did not stop when its input closed") from None
    if server.reader is not None:
        server.reader.join(timeout=10)
    if code != 0:
        raise SmokeTestError(f"the server stopped with exit code {code}")
    if (data_dir / "pgdata" / "postmaster.pid").exists():
        raise SmokeTestError("PostgreSQL is still running after the server stopped")


def read_initial_login(data_dir: Path) -> tuple[str, str]:
    text = (data_dir / "initial-password.txt").read_text(encoding="utf-8-sig")
    username = re.search(r"^Username\b.*:\s*(\S+)\s*$", text, re.MULTILINE)
    password = re.search(r"^Password\b.*:\s*(\S+)\s*$", text, re.MULTILINE)
    if not (username and password):
        raise SmokeTestError("initial-password.txt has no username or password line")
    return username.group(1), password.group(1)


def check_login(base: str, username: str, password: str) -> None:
    form = urllib.parse.urlencode({"username": username, "password": password}).encode()
    status, _, body = http(
        "POST",
        base + "/auth/login",
        data=form,
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    if status != 200:
        raise SmokeTestError(f"login failed with status {status}")
    token = json.loads(body)["access_token"]
    status, _, body = http(
        "GET", base + "/auth/me", headers={"Authorization": f"Bearer {token}"}
    )
    me = json.loads(body)
    if status != 200 or me.get("username") != username or me.get("role") != "owner":
        raise SmokeTestError(f"/auth/me answered {status}: {me}")


def check_cors(base: str) -> None:
    status, headers, _ = http(
        "OPTIONS",
        base + "/auth/login",
        headers={
            "Origin": TAURI_ORIGIN,
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type",
        },
    )
    allowed = {key.lower(): value for key, value in headers.items()}.get(
        "access-control-allow-origin"
    )
    if status != 200 or allowed != TAURI_ORIGIN:
        raise SmokeTestError(
            f"CORS preflight for {TAURI_ORIGIN}: {status}, {allowed!r}"
        )


def check_logs_hold_no_secret(data_dir: Path, password: str) -> None:
    config = json.loads((data_dir / "server.json").read_text(encoding="utf-8"))
    secrets = [password, config["secret_key"], config["db_password"]]
    for log_file in (data_dir / "logs").glob("*.log*"):
        text = log_file.read_text(encoding="utf-8", errors="replace")
        if any(secret in text for secret in secrets):
            raise SmokeTestError(f"a secret appears in {log_file.name}")


def print_logs(data_dir: Path) -> None:
    for log_file in sorted((data_dir / "logs").glob("*.log")):
        lines = log_file.read_text(encoding="utf-8", errors="replace").splitlines()
        print(f"----- {log_file.name} (last 40 lines) -----")
        print("\n".join(lines[-40:]))


def run(command: list[str], pg_bin: Path, data_dir: Path) -> None:
    print("1/2 first start", flush=True)
    server = start_server(command, data_dir, pg_bin)
    try:
        username, password = read_initial_login(data_dir)
        check_login(server.base, username, password)
        check_cors(server.base)
    finally:
        stop_server(server, data_dir)
    if server.stages() != ["init", "start", "migrate", "open"]:
        raise SmokeTestError(f"first start reported {server.stages()}")
    first_password_file = (data_dir / "initial-password.txt").read_bytes()

    print("2/2 second start", flush=True)
    server = start_server(command, data_dir, pg_bin)
    try:
        check_login(server.base, username, password)
    finally:
        stop_server(server, data_dir)
    if server.stages() != ["start", "open"]:
        raise SmokeTestError(f"second start reported {server.stages()}")
    if (data_dir / "backups").exists():
        raise SmokeTestError("a backup was made although the database did not change")
    if (data_dir / "initial-password.txt").read_bytes() != first_password_file:
        raise SmokeTestError("the second start changed the initial password")
    check_logs_hold_no_secret(data_dir, password)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--pg-bin", required=True, type=Path)
    parser.add_argument(
        "--server",
        type=Path,
        help="the frozen chemstock-server program "
        "(default: python -m chemstock.launcher)",
    )
    args = parser.parse_args()
    command = (
        [str(args.server.absolute())]
        if args.server
        else [sys.executable, "-m", "chemstock.launcher"]
    )
    # Not tempfile.TemporaryDirectory: on Windows, Python 3.13 gives that folder
    # an access list for its owner, SYSTEM and Administrators only. On a CI
    # runner (an elevated administrator) the owner is the Administrators group,
    # which initdb's restricted token cannot use: "Permission denied". A plain
    # folder in the temp folder keeps the user's own permissions, like
    # %LOCALAPPDATA%\ChemStockData does in the real app.
    work = Path(tempfile.gettempdir()) / f"chemstock-smoke-{uuid.uuid4().hex[:8]}"
    data_dir = work / "data"
    data_dir.mkdir(parents=True)
    try:
        run(command, args.pg_bin.absolute(), data_dir)
    except SmokeTestError as error:
        print_logs(data_dir)
        print(f"SMOKE TEST FAILED: {error}", file=sys.stderr)
        return 1
    except Exception:
        print_logs(data_dir)
        raise
    finally:
        shutil.rmtree(work, ignore_errors=True)
    print("Smoke test passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
