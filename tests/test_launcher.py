from __future__ import annotations

import json
import socket
import struct
import sys
import threading
import time
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Iterator

import pytest

import launcher
from launcher import (
    APP_SCRIPT,
    HOST,
    ICON_ICO,
    ICON_PNG,
    PORT,
    PROJECT_ROOT,
    VENV_PYTHON,
    AcademyLauncher,
    LauncherError,
    ServerController,
    ServerState,
    run_installation_check,
)

FAKE_SERVER_SCRIPT = """\
import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = int(sys.argv[1])


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/api/health":
            body = {"status": "ok"}
        elif self.path == "/api/settings/start-date":
            body = {"start_date": None}
        else:
            self.send_response(404)
            self.end_headers()
            return
        payload = json.dumps(body).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def log_message(self, format, *args):
        pass


ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
"""


def free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


class _JsonHandler(BaseHTTPRequestHandler):
    routes: dict[str, tuple[int, dict[str, Any]]] = {}

    def do_GET(self) -> None:  # noqa: N802 - stdlib handler naming
        route = self.routes.get(self.path)
        if route is None:
            self.send_response(404)
            self.end_headers()
            return
        status, body = route
        payload = json.dumps(body).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def log_message(self, format: str, *args: Any) -> None:
        pass


def _handler(routes: dict[str, tuple[int, dict[str, Any]]]) -> type[BaseHTTPRequestHandler]:
    return type("JsonHandler", (_JsonHandler,), {"routes": routes})


@contextmanager
def json_server(
    routes: dict[str, tuple[int, dict[str, Any]]],
) -> Iterator[int]:
    server = ThreadingHTTPServer((HOST, 0), _handler(routes))
    server.daemon_threads = True
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield int(server.server_port)
    finally:
        server.shutdown()
        thread.join(timeout=5)
        server.server_close()


ACADEMY_ROUTES = {
    "/api/health": (200, {"status": "ok"}),
    "/api/settings/start-date": (200, {"start_date": None}),
}


def write_fake_server(tmp_path: Path) -> Path:
    script = tmp_path / "fake_academy_server.py"
    script.write_text(FAKE_SERVER_SCRIPT, encoding="utf-8")
    return script


def read_real_log_tail(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace")


def test_launcher_paths_and_defaults() -> None:
    assert PROJECT_ROOT == Path(launcher.__file__).resolve().parent
    assert HOST == "127.0.0.1"
    assert PORT == 5000
    assert VENV_PYTHON == PROJECT_ROOT / ".venv" / "Scripts" / "python.exe"
    assert APP_SCRIPT == PROJECT_ROOT / "app.py"

    controller = ServerController()
    assert controller.base_url == "http://127.0.0.1:5000"
    assert controller.build_command() == [str(VENV_PYTHON), str(APP_SCRIPT)]


def test_icon_assets_are_valid() -> None:
    assert ICON_PNG.is_file()
    png = ICON_PNG.read_bytes()
    assert png[:8] == b"\x89PNG\r\n\x1a\n"
    width, height = struct.unpack(">II", png[16:24])
    assert (width, height) == (256, 256)

    assert ICON_ICO.is_file()
    ico = ICON_ICO.read_bytes()
    reserved, image_type, count = struct.unpack_from("<HHH", ico, 0)
    assert (reserved, image_type) == (0, 1)
    assert count >= 5
    widths = set()
    for index in range(count):
        entry_width = ico[6 + index * 16]
        widths.add(entry_width or 256)
    assert {256, 128, 64, 48, 32, 16}.issubset(widths)


def test_probe_classifies_missing_academy_and_foreign_services() -> None:
    closed_port = free_port()
    assert (
        ServerController(port=closed_port).probe(timeout=0.4)
        is ServerState.NOT_RUNNING
    )

    with json_server(ACADEMY_ROUTES) as port:
        assert ServerController(port=port).probe() is ServerState.ACADEMY

    with json_server({"/api/health": (200, {"status": "ok"})}) as port:
        assert ServerController(port=port).probe() is ServerState.FOREIGN

    with json_server({"/api/health": (200, {"status": "degraded"})}) as port:
        assert ServerController(port=port).probe() is ServerState.FOREIGN

    with json_server({"/api/health": (500, {"status": "ok"})}) as port:
        assert ServerController(port=port).probe() is ServerState.FOREIGN


def test_start_and_stop_managed_child_process(tmp_path: Path) -> None:
    port = free_port()
    script = write_fake_server(tmp_path)
    log_path = tmp_path / "server.log"
    controller = ServerController(
        port=port,
        command=[sys.executable, str(script), str(port)],
        log_path=log_path,
    )

    assert controller.start(timeout=10.0) == "started"
    process = controller.process
    assert process is not None
    assert controller.is_managed_running()
    assert controller.probe() is ServerState.ACADEMY

    assert controller.stop() is True
    assert controller.process is None
    assert not controller.is_managed_running()
    assert process.poll() is not None
    assert controller.probe(timeout=0.4) is ServerState.NOT_RUNNING
    assert not launcher._port_open(HOST, port, timeout=0.3)
    assert controller.stop() is False


def test_start_failure_reports_useful_log_output(tmp_path: Path) -> None:
    port = free_port()
    script = tmp_path / "broken_server.py"
    script.write_text(
        "import sys\n"
        "sys.stderr.write('simulated startup failure: missing curriculum\\n')\n"
        "raise SystemExit(3)\n",
        encoding="utf-8",
    )
    log_path = tmp_path / "server.log"
    controller = ServerController(
        port=port,
        command=[sys.executable, str(script)],
        log_path=log_path,
    )

    with pytest.raises(LauncherError) as excinfo:
        controller.start(timeout=8.0)

    message = str(excinfo.value)
    assert "exit code 3" in message
    assert "simulated startup failure" in message
    assert "simulated startup failure" in read_real_log_tail(log_path)
    assert controller.process is None
    assert not controller.is_managed_running()


def test_start_timeout_stops_child_and_explains(tmp_path: Path) -> None:
    port = free_port()
    script = tmp_path / "silent_server.py"
    script.write_text("import time\ntime.sleep(30)\n", encoding="utf-8")
    log_path = tmp_path / "server.log"
    controller = ServerController(
        port=port,
        command=[sys.executable, str(script)],
        log_path=log_path,
    )

    started = time.monotonic()
    with pytest.raises(LauncherError, match="did not become ready within 1 seconds"):
        controller.start(timeout=1.0)
    elapsed = time.monotonic() - started

    assert elapsed < 8.0
    assert controller.process is None
    assert not controller.is_managed_running()
    assert log_path.is_file()


def test_already_running_academy_is_reused_and_not_stopped() -> None:
    with json_server(ACADEMY_ROUTES) as port:
        controller = ServerController(
            port=port,
            command=[sys.executable, "-c", "raise SystemExit(99)"],
        )

        assert controller.start(timeout=3.0) == "already_running"
        assert controller.process is None
        assert controller.stop() is False
        assert controller.probe() is ServerState.ACADEMY


def test_foreign_port_is_reported_and_left_alone() -> None:
    routes = {"/api/health": (200, {"status": "ok"})}
    with json_server(routes) as port:
        controller = ServerController(
            port=port,
            command=[sys.executable, "-c", "raise SystemExit(99)"],
        )

        with pytest.raises(LauncherError, match="already in use by another application"):
            controller.start(timeout=3.0)

        assert controller.process is None
        assert controller.stop() is False
        assert controller.probe() is ServerState.FOREIGN


def test_missing_virtual_environment_is_reported(tmp_path: Path) -> None:
    controller = ServerController(
        port=free_port(),
        python_path=tmp_path / "missing-venv" / "Scripts" / "python.exe",
        app_script=PROJECT_ROOT / "app.py",
    )

    with pytest.raises(LauncherError, match="virtual environment was not found"):
        controller.start(timeout=2.0)
    assert controller.process is None


def test_missing_app_script_is_reported(tmp_path: Path) -> None:
    controller = ServerController(
        port=free_port(),
        python_path=Path(sys.executable),
        app_script=tmp_path / "missing_app.py",
    )

    with pytest.raises(LauncherError, match="entry point could not be found"):
        controller.start(timeout=2.0)
    assert controller.process is None


def test_installation_check_passes_without_touching_learner_database(
    capsys: pytest.CaptureFixture[str],
) -> None:
    db_path = PROJECT_ROOT / "data" / "academy.sqlite3"
    before = db_path.stat().st_mtime_ns if db_path.exists() else None

    assert run_installation_check() == 0

    output = capsys.readouterr().out
    assert "installation check passed" in output
    after = db_path.stat().st_mtime_ns if db_path.exists() else None
    assert after == before


def test_windows_setup_scripts_cover_required_steps() -> None:
    ps1 = (PROJECT_ROOT / "setup_windows.ps1").read_text(encoding="utf-8")
    for snippet in (
        "Find-BootstrapPython",
        ".venv",
        "requirements.txt",
        "pip install",
        "launcher.py",
        "--check",
        "Tkinter",
        "pythonw.exe",
        "CreateShortcut",
        "IconLocation",
        "GSoC Academy.lnk",
        "GetFolderPath(\"Desktop\")",
    ):
        assert snippet in ps1

    bat = (PROJECT_ROOT / "setup_windows.bat").read_text(encoding="utf-8")
    assert "setup_windows.ps1" in bat
    assert "ExecutionPolicy Bypass" in bat


def _pump_until(root: Any, predicate: Any, timeout: float = 10.0) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        root.update()
        if predicate():
            return True
        time.sleep(0.04)
    return predicate()


def _make_tk_root() -> Any:
    tk = pytest.importorskip("tkinter")
    last_error: Exception | None = None
    # A previous test may have just destroyed its root window; give Tk a few
    # milliseconds to release it before treating the display as unavailable.
    for _ in range(8):
        try:
            root = tk.Tk()
            root.withdraw()
            return root
        except tk.TclError as exc:
            last_error = exc
            time.sleep(0.2)
    pytest.skip(f"A Tk display is not available in this environment: {last_error}")


def test_launcher_window_states_and_error_display(tmp_path: Path) -> None:
    root = _make_tk_root()
    controller = ServerController(log_path=tmp_path / "missing.log")
    try:
        app = AcademyLauncher(
            root, controller, auto_start=False, open_browser=False
        )
        assert app.state == "stopped"
        assert app.status_title.cget("text") == "Academy is stopped"
        assert app.open_button.cget("text") == "Start & Open Academy"
        assert str(app.stop_button.cget("state")) == "disabled"

        app._set_state("starting")
        assert app.status_title.cget("text") == "Starting Academy…"
        assert app.open_button.cget("text") == "Starting…"

        app._set_state("running")
        assert app.status_title.cget("text") == "Academy is running"
        assert app.open_button.cget("text") == "Open in Browser"
        assert str(app.stop_button.cget("state")) == "normal"

        app._set_state("external")
        assert app.status_title.cget("text") == "Academy is already running"
        assert str(app.stop_button.cget("state")) == "disabled"

        app.error_text = "simulated startup failure"
        app._set_state("error")
        assert app.status_title.cget("text") == "Academy could not start"
        assert app.open_button.cget("text") == "Try Again"
        assert "simulated startup failure" in app.error_box.get("1.0", "end")
        app.on_close()
    finally:
        try:
            root.destroy()
        except Exception:
            pass


def test_open_academy_opens_default_browser_only_when_ready(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    root = _make_tk_root()
    controller = ServerController(log_path=tmp_path / "missing.log")
    calls: list[tuple[str, int]] = []

    def fake_open(url: str, new: int = 0) -> bool:
        calls.append((url, new))
        return True

    monkeypatch.setattr(launcher.webbrowser, "open", fake_open)
    try:
        app = AcademyLauncher(root, controller, auto_start=False, open_browser=True)
        app._set_state("stopped")
        app.open_academy()
        assert calls == []

        app._set_state("running")
        app.open_academy()
        assert calls == [(controller.base_url, 2)]

        # A successful auto-start opens the browser once the server is ready.
        app._handle_event("started", "started")
        assert calls == [(controller.base_url, 2), (controller.base_url, 2)]
        app.on_close()
    finally:
        try:
            root.destroy()
        except Exception:
            pass


def test_launcher_window_starts_stops_and_cleans_up_server(tmp_path: Path) -> None:
    port = free_port()
    script = write_fake_server(tmp_path)
    controller = ServerController(
        port=port,
        command=[sys.executable, str(script), str(port)],
        log_path=tmp_path / "server.log",
    )
    root = _make_tk_root()
    try:
        # auto_start simulates double-clicking the desktop shortcut.
        app = AcademyLauncher(root, controller, auto_start=True, open_browser=False)
        assert _pump_until(root, lambda: app.state in {"running", "error"})
        assert app.state == "running", app.error_text
        assert controller.is_managed_running()
        assert app.status_title.cget("text") == "Academy is running"

        app.stop_academy()
        assert _pump_until(root, lambda: app.state == "stopped")
        assert not controller.is_managed_running()
        assert app.status_title.cget("text") == "Academy is stopped"

        # Clicking the Start/Open button starts and opens the server again.
        app.on_open_clicked()
        assert _pump_until(root, lambda: app.state in {"running", "error"})
        assert app.state == "running", app.error_text
        assert controller.is_managed_running()

        # Closing the launcher cleanly stops the child it started.
        app.on_close()
        assert not controller.is_managed_running()
        assert controller.process is None
    finally:
        controller.stop()
        try:
            root.destroy()
        except Exception:
            pass
