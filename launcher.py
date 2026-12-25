"""Lightweight Windows desktop launcher for GSoC Academy.

Run with the project's virtual-environment ``pythonw.exe`` (normally via the
desktop shortcut created by ``setup_windows.ps1``). The launcher starts the
existing Flask application as a child process, waits until it responds on
127.0.0.1, opens the default browser, and stops only the server process it
started when the window is closed.
"""

from __future__ import annotations

import argparse
import http.client
import json
import os
import queue
import socket
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
import webbrowser
from enum import Enum
from pathlib import Path
from typing import Any

import tkinter as tk
from tkinter import ttk

PROJECT_ROOT = Path(__file__).resolve().parent
HOST = "127.0.0.1"
PORT = 5000
BASE_URL = f"http://{HOST}:{PORT}"

VENV_PYTHON = PROJECT_ROOT / ".venv" / "Scripts" / "python.exe"
APP_SCRIPT = PROJECT_ROOT / "app.py"
ICON_ICO = PROJECT_ROOT / "assets" / "gsoc-academy.ico"
ICON_PNG = PROJECT_ROOT / "assets" / "gsoc-academy.png"
LOGO_PNG = PROJECT_ROOT / "assets" / "gsoc-academy-80.png"
SERVER_LOG = PROJECT_ROOT / "data" / "launcher-server.log"
START_TIMEOUT = 20.0
WINDOW_WIDTH = 590
WINDOW_HEIGHT = 492
ERROR_WINDOW_HEIGHT = 660

# Palette shared with the web frontend: pearl backgrounds, charcoal ink and
# muted sage/terracotta accents.
COLORS = {
    "bg": "#f6f3ed",
    "surface": "#fffdf9",
    "surface_soft": "#f1ede4",
    "ink": "#25231f",
    "ink_soft": "#4f4b43",
    "muted": "#756f65",
    "muted_light": "#938c80",
    "border": "#e6e0d5",
    "sage": "#486451",
    "lavender": "#655987",
    "peach": "#995f40",
    "rose": "#96534f",
    "rose_bg": "#f8ecea",
    "butter": "#a7783e",
}

# Always talk to the local Flask process directly; ignore any system HTTP proxy.
_LOCAL_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))
_NETWORK_ERRORS = (
    urllib.error.URLError,
    urllib.error.HTTPError,
    http.client.HTTPException,
    OSError,
    TimeoutError,
    ValueError,
)


class ServerState(Enum):
    """Classification of what is currently listening on the launcher port."""

    NOT_RUNNING = "not_running"
    ACADEMY = "academy"
    FOREIGN = "foreign"


class LauncherError(RuntimeError):
    """A user-facing launcher failure with a clear explanation."""


class LauncherCancelled(RuntimeError):
    """Raised internally when a pending startup is cancelled by window close."""


def _get_json(url: str, timeout: float) -> Any:
    request = urllib.request.Request(url, headers={"Accept": "application/json"})
    with _LOCAL_OPENER.open(request, timeout=timeout) as response:
        if response.status != 200:
            raise ValueError(f"Unexpected HTTP status {response.status}")
        return json.loads(response.read().decode("utf-8"))


def _port_open(host: str, port: int, timeout: float = 0.35) -> bool:
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


class ServerController:
    """Start, probe and stop one GSoC Academy Flask child process."""

    def __init__(
        self,
        *,
        host: str = HOST,
        port: int = PORT,
        python_path: Path | None = None,
        app_script: Path | None = None,
        log_path: Path | None = None,
        command: list[str] | None = None,
        start_timeout: float = START_TIMEOUT,
    ) -> None:
        self.host = host
        self.port = port
        self.python_path = Path(python_path) if python_path is not None else VENV_PYTHON
        self.app_script = Path(app_script) if app_script is not None else APP_SCRIPT
        self.log_path = Path(log_path) if log_path is not None else SERVER_LOG
        self._command = list(command) if command is not None else None
        self.start_timeout = start_timeout
        self.process: subprocess.Popen[bytes] | None = None

    @property
    def base_url(self) -> str:
        return f"http://{self.host}:{self.port}"

    def build_command(self) -> list[str]:
        if self._command is not None:
            return list(self._command)
        return [str(self.python_path), str(self.app_script)]

    def validate_environment(self) -> None:
        if self._command is not None:
            return
        if not self.python_path.is_file():
            raise LauncherError(
                "The project virtual environment was not found.\n\n"
                f"Expected interpreter: {self.python_path}\n\n"
                "Run setup_windows.bat from the project folder to create the "
                "virtual environment and desktop shortcut, then try again."
            )
        if not self.app_script.is_file():
            raise LauncherError(
                "The GSoC Academy application entry point could not be found.\n\n"
                f"Expected file: {self.app_script}"
            )

    def probe(self, timeout: float = 1.0) -> ServerState:
        """Classify the service on the launcher port without changing it."""
        try:
            health = _get_json(f"{self.base_url}/api/health", timeout)
        except urllib.error.HTTPError:
            return ServerState.FOREIGN
        except _NETWORK_ERRORS:
            return (
                ServerState.FOREIGN
                if _port_open(self.host, self.port, timeout=min(timeout, 0.35))
                else ServerState.NOT_RUNNING
            )

        if health != {"status": "ok"}:
            return ServerState.FOREIGN

        try:
            start_date = _get_json(f"{self.base_url}/api/settings/start-date", timeout)
        except _NETWORK_ERRORS:
            return ServerState.FOREIGN

        if isinstance(start_date, dict) and "start_date" in start_date:
            return ServerState.ACADEMY
        return ServerState.FOREIGN

    def is_managed_running(self) -> bool:
        return self.process is not None and self.process.poll() is None

    def read_log_tail(self, max_lines: int = 6, max_chars: int = 800) -> str:
        try:
            text = self.log_path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            return ""
        lines = [line.rstrip() for line in text.splitlines() if line.strip()]
        tail = "\n".join(lines[-max_lines:])
        if len(tail) > max_chars:
            tail = tail[-max_chars:]
        return tail.strip()

    def _port_conflict_message(self) -> str:
        return (
            f"Port {self.port} is already in use by another application on "
            f"{self.host}.\n\n"
            "GSoC Academy did not start another server and did not close that "
            "application. Close the other application or free the port, then "
            "try again."
        )

    def _failure_message(self, returncode: int, tail: str) -> str:
        message = (
            "The local server stopped before it became ready "
            f"(exit code {returncode})."
        )
        if tail:
            message += f"\n\nLast server output:\n{tail}"
        else:
            message += "\n\nNo server output was written. Check the server log."
        return message

    def start(
        self,
        timeout: float | None = None,
        cancel_event: threading.Event | None = None,
    ) -> str:
        """Start the server and wait for readiness.

        Returns ``"started"`` when this controller launched the server, or
        ``"already_running"`` when an existing GSoC Academy instance answered.
        """
        timeout = self.start_timeout if timeout is None else timeout
        current = self.probe(timeout=0.8)
        if current is ServerState.ACADEMY:
            return "already_running"
        if current is ServerState.FOREIGN:
            raise LauncherError(self._port_conflict_message())
        if self.is_managed_running():
            return "started"

        self.validate_environment()
        try:
            self.log_path.parent.mkdir(parents=True, exist_ok=True)
            log_handle = self.log_path.open("w", encoding="utf-8", errors="replace")
        except OSError as exc:
            raise LauncherError(
                f"The launcher log file could not be created: {self.log_path}\n\n{exc}"
            ) from exc

        env = os.environ.copy()
        env["PYTHONUNBUFFERED"] = "1"
        env.setdefault("PYTHONIOENCODING", "utf-8")
        creationflags = 0
        if os.name == "nt":
            creationflags = (
                getattr(subprocess, "CREATE_NO_WINDOW", 0)
                | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
            )

        try:
            self.process = subprocess.Popen(
                self.build_command(),
                cwd=str(PROJECT_ROOT),
                stdin=subprocess.DEVNULL,
                stdout=log_handle,
                stderr=subprocess.STDOUT,
                env=env,
                creationflags=creationflags,
            )
        except OSError as exc:
            self.process = None
            raise LauncherError(
                "The local server process could not be started.\n\n"
                f"Command: {' '.join(self.build_command())}\n\n{exc}"
            ) from exc
        finally:
            log_handle.close()

        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            if cancel_event is not None and cancel_event.is_set():
                self.stop()
                raise LauncherCancelled()

            process = self.process
            if process is None:
                break
            returncode = process.poll()
            if returncode is not None:
                tail = self.read_log_tail()
                self.process = None
                # Two launchers starting at once can race: if the other one
                # won the port, treat this as an already-running instance.
                if self.probe(timeout=0.5) is ServerState.ACADEMY:
                    return "already_running"
                raise LauncherError(self._failure_message(returncode, tail))

            if self.probe(timeout=0.4) is ServerState.ACADEMY:
                return "started"
            time.sleep(0.2)

        if cancel_event is not None and cancel_event.is_set():
            self.stop()
            raise LauncherCancelled()

        self.stop()
        tail = self.read_log_tail()
        message = (
            f"The local server did not become ready within {int(timeout)} seconds."
        )
        if tail:
            message += f"\n\nLast server output:\n{tail}"
        raise LauncherError(message)

    def stop(self) -> bool:
        """Stop only the child process owned by this controller.

        Returns True if this controller had a managed process to stop, False
        otherwise. An already-running external instance is never touched.
        """
        process = self.process
        if process is None:
            return False
        self.process = None

        if process.poll() is None:
            try:
                process.terminate()
            except OSError:
                pass
            try:
                process.wait(timeout=5.0)
            except subprocess.TimeoutExpired:
                try:
                    process.kill()
                except OSError:
                    pass
                try:
                    process.wait(timeout=3.0)
                except subprocess.TimeoutExpired:
                    pass
        else:
            try:
                process.wait(timeout=0.2)
            except (OSError, subprocess.TimeoutExpired):
                pass

        # Give the local socket a brief moment to close so an immediate restart
        # does not mistake the shutting-down child for an external instance.
        deadline = time.monotonic() + 2.0
        while time.monotonic() < deadline:
            if self.probe(timeout=0.25) is not ServerState.ACADEMY:
                break
            time.sleep(0.1)
        return True


def run_installation_check() -> int:
    """Verify Flask, templates, content and an ephemeral HTTP server.

    Uses a temporary SQLite database so running setup never touches learner
    progress in ``data/academy.sqlite3``.
    """
    import logging
    import tempfile

    werkzeug_logger = logging.getLogger("werkzeug")
    previous_level = werkzeug_logger.level
    werkzeug_logger.setLevel(logging.ERROR)
    try:
        from werkzeug.serving import make_server

        from academy import create_app

        with tempfile.TemporaryDirectory(prefix="gsoc-academy-check-") as tmp:
            app = create_app(
                {
                    "DATABASE": str(Path(tmp) / "smoke.sqlite3"),
                    # The installation check runs in-process; do not leave a
                    # background sync thread alive after the temp DB is removed.
                    "SYNC_BACKGROUND": False,
                }
            )
            server = make_server(HOST, 0, app, threaded=True)
            port = server.server_port
            thread = threading.Thread(
                target=server.serve_forever,
                name="gsoc-academy-smoke-server",
                daemon=True,
            )
            thread.start()
            try:
                base = f"http://{HOST}:{port}"
                health = _get_json(f"{base}/api/health", 5.0)
                if health != {"status": "ok"}:
                    raise RuntimeError("The health endpoint returned an unexpected response.")
                programme = _get_json(f"{base}/api/programme", 10.0)
                if not isinstance(programme, dict) or "weeks" not in programme:
                    raise RuntimeError("The programme endpoint returned an unexpected payload.")
                with _LOCAL_OPENER.open(f"{base}/", timeout=5.0) as response:
                    if response.status != 200:
                        raise RuntimeError(f"The dashboard returned HTTP {response.status}.")
                    html = response.read().decode("utf-8", errors="replace")
                    if 'data-page="dashboard"' not in html:
                        raise RuntimeError("The dashboard page shell did not render.")
            finally:
                server.shutdown()
                thread.join(timeout=5.0)
                server.server_close()
    except Exception as exc:  # pragma: no cover - exercised via CLI/setup
        print(f"GSoC Academy installation check failed: {exc}", file=sys.stderr)
        return 1
    finally:
        werkzeug_logger.setLevel(previous_level)

    print(
        "GSoC Academy installation check passed: Flask app, templates, "
        "curriculum content and local HTTP server are ready."
    )
    return 0


class AcademyLauncher:
    """Tkinter control window for the local GSoC Academy server."""

    def __init__(
        self,
        root: tk.Tk,
        controller: ServerController | None = None,
        *,
        auto_start: bool = True,
        open_browser: bool = True,
    ) -> None:
        self.root = root
        self.controller = controller or ServerController()
        self.auto_open_browser = open_browser
        self.events: queue.Queue[tuple[str, str | None]] = queue.Queue()
        self.cancel_event = threading.Event()
        self.worker_thread: threading.Thread | None = None
        self.stop_thread: threading.Thread | None = None
        self.state = "stopped"
        self.starting = False
        self.stopping = False
        self.closing = False
        self.error_text = ""
        self.logo_photo: tk.PhotoImage | None = None
        self._raw_icon: tk.PhotoImage | None = None
        self._expanded = False
        self._screen_width = 0
        self._screen_height = 0

        self._configure_window()
        self._configure_styles()
        self._build_ui()
        self._set_state("stopped")
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)
        self.root.after(80, self._drain_events)
        self.root.after(1500, self._monitor_server)
        if auto_start:
            self.root.after(250, self.start_academy)

    def _configure_window(self) -> None:
        self.root.title("GSoC Academy")
        self.root.configure(bg=COLORS["bg"])
        self.root.resizable(False, False)
        self._screen_width = self.root.winfo_screenwidth()
        self._screen_height = self.root.winfo_screenheight()
        self._apply_window_geometry(expanded=False)

        if ICON_ICO.is_file():
            try:
                self.root.iconbitmap(default=str(ICON_ICO))
            except tk.TclError:
                pass
        if ICON_PNG.is_file():
            try:
                self._raw_icon = tk.PhotoImage(file=str(ICON_PNG))
                self.root.iconphoto(True, self._raw_icon)
            except tk.TclError:
                self._raw_icon = None
        if LOGO_PNG.is_file():
            try:
                self.logo_photo = tk.PhotoImage(file=str(LOGO_PNG))
            except tk.TclError:
                self.logo_photo = None
        elif self._raw_icon is not None:
            self.logo_photo = self._raw_icon.subsample(4, 4)

    def _apply_window_geometry(self, *, expanded: bool) -> None:
        height = ERROR_WINDOW_HEIGHT if expanded else WINDOW_HEIGHT
        x = max(0, (self._screen_width - WINDOW_WIDTH) // 2)
        base_y = max(20, (self._screen_height - WINDOW_HEIGHT) // 3)
        if expanded:
            y = max(10, min(base_y, self._screen_height - height - 20))
        else:
            y = base_y
        self.root.geometry(f"{WINDOW_WIDTH}x{height}+{x}+{y}")

    def _configure_styles(self) -> None:
        style = ttk.Style(self.root)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure(
            "Primary.TButton",
            background=COLORS["ink"],
            foreground="#fffdf9",
            borderwidth=0,
            focusthickness=0,
            padding=(18, 11),
            font=("Segoe UI", 10, "bold"),
        )
        style.map(
            "Primary.TButton",
            background=[
                ("disabled", "#d9d2c6"),
                ("active", "#3a372f"),
                ("pressed", "#1d1b17"),
            ],
            foreground=[("disabled", "#8d867a")],
        )
        style.configure(
            "Secondary.TButton",
            background=COLORS["surface"],
            foreground=COLORS["ink"],
            bordercolor=COLORS["border"],
            lightcolor=COLORS["surface"],
            darkcolor=COLORS["surface"],
            borderwidth=1,
            focusthickness=0,
            padding=(16, 10),
            font=("Segoe UI", 10, "bold"),
        )
        style.map(
            "Secondary.TButton",
            background=[
                ("disabled", COLORS["surface_soft"]),
                ("active", COLORS["surface_soft"]),
                ("pressed", COLORS["border"]),
            ],
            foreground=[("disabled", COLORS["muted_light"])],
            bordercolor=[("disabled", COLORS["border"])],
        )
        style.configure(
            "Launcher.Horizontal.TProgressbar",
            troughcolor=COLORS["surface_soft"],
            background=COLORS["lavender"],
            bordercolor=COLORS["surface_soft"],
            lightcolor=COLORS["lavender"],
            darkcolor=COLORS["lavender"],
            thickness=5,
        )

    def _build_ui(self) -> None:
        bg = COLORS["bg"]
        surface = COLORS["surface"]
        outer = tk.Frame(self.root, bg=bg, padx=28, pady=22)
        outer.pack(fill="both", expand=True)

        footer = tk.Frame(outer, bg=bg)
        footer.pack(side="bottom", fill="x", pady=(12, 0))
        tk.Label(
            footer,
            text=f"Local only · {HOST}:{self.controller.port}",
            font=("Segoe UI", 9),
            bg=bg,
            fg=COLORS["muted_light"],
        ).pack(side="left")
        self.browser_link = tk.Label(
            footer,
            text=f"Open {self.controller.base_url}",
            font=("Segoe UI", 9, "underline"),
            bg=bg,
            fg=COLORS["muted_light"],
            cursor="arrow",
        )
        self.browser_link.pack(side="right")
        self.browser_link.bind("<Button-1>", lambda _event: self.open_academy())

        header = tk.Frame(outer, bg=bg)
        header.pack(side="top", fill="x")
        if self.logo_photo is not None:
            logo = tk.Label(header, image=self.logo_photo, bg=bg)
            logo.pack(side="left", padx=(0, 14))
        title_col = tk.Frame(header, bg=bg)
        title_col.pack(side="left", fill="x", expand=True)
        tk.Label(
            title_col,
            text="LOCAL LEARNING WORKSPACE",
            font=("Segoe UI", 8, "bold"),
            bg=bg,
            fg=COLORS["peach"],
        ).pack(anchor="w")
        tk.Label(
            title_col,
            text="GSoC Academy",
            font=("Segoe UI", 22, "bold"),
            bg=bg,
            fg=COLORS["ink"],
        ).pack(anchor="w", pady=(1, 1))
        tk.Label(
            title_col,
            text="Your 12-week open-source preparation workspace.",
            font=("Segoe UI", 10),
            bg=bg,
            fg=COLORS["muted"],
        ).pack(anchor="w")

        card = tk.Frame(
            outer,
            bg=surface,
            highlightbackground=COLORS["border"],
            highlightthickness=1,
            padx=20,
            pady=16,
        )
        card.pack(side="top", fill="x", pady=(18, 14))

        status_row = tk.Frame(card, bg=surface)
        status_row.pack(fill="x")
        self.dot = tk.Canvas(
            status_row,
            width=16,
            height=16,
            bg=surface,
            highlightthickness=0,
        )
        self.dot.pack(side="left", anchor="n", padx=(0, 10), pady=(3, 0))
        self.dot_item = self.dot.create_oval(
            2, 2, 14, 14, fill=COLORS["muted_light"], outline=""
        )
        text_col = tk.Frame(status_row, bg=surface)
        text_col.pack(side="left", fill="x", expand=True)
        self.status_title = tk.Label(
            text_col,
            text="Academy is stopped",
            font=("Segoe UI", 12, "bold"),
            bg=surface,
            fg=COLORS["ink"],
            anchor="w",
            justify="left",
        )
        self.status_title.pack(fill="x")
        self.status_detail = tk.Label(
            text_col,
            text="",
            font=("Segoe UI", 9),
            bg=surface,
            fg=COLORS["muted"],
            anchor="w",
            justify="left",
            wraplength=455,
        )
        self.status_detail.pack(fill="x", pady=(4, 0))

        self.progress = ttk.Progressbar(
            card,
            mode="indeterminate",
            style="Launcher.Horizontal.TProgressbar",
            length=480,
        )

        self.error_box = tk.Text(
            card,
            height=4,
            wrap="word",
            font=("Consolas", 9),
            bg=COLORS["rose_bg"],
            fg="#6b3c38",
            relief="flat",
            padx=10,
            pady=8,
            highlightthickness=0,
            borderwidth=0,
            cursor="arrow",
        )
        self.error_box.configure(state="disabled")
        self.log_button = tk.Button(
            card,
            text="View server log",
            command=self.open_log,
            relief="flat",
            bd=0,
            bg=surface,
            fg=COLORS["sage"],
            activebackground=surface,
            activeforeground=COLORS["ink"],
            cursor="hand2",
            font=("Segoe UI", 9, "underline"),
            padx=0,
            pady=0,
        )

        actions = tk.Frame(outer, bg=bg)
        actions.pack(side="top", fill="x")
        actions.columnconfigure(0, weight=1)
        actions.columnconfigure(1, weight=0)
        self.open_button = ttk.Button(
            actions,
            text="Start & Open Academy",
            style="Primary.TButton",
            command=self.on_open_clicked,
        )
        self.open_button.grid(row=0, column=0, sticky="ew")
        self.stop_button = ttk.Button(
            actions,
            text="Stop Academy",
            style="Secondary.TButton",
            command=self.stop_academy,
            state="disabled",
        )
        self.stop_button.grid(row=0, column=1, sticky="ew", padx=(10, 0))
        self.open_button.focus_set()

    def _set_state(self, state: str) -> None:
        self.state = state
        dot_colors = {
            "stopped": COLORS["muted_light"],
            "starting": COLORS["butter"],
            "running": COLORS["sage"],
            "external": COLORS["sage"],
            "stopping": COLORS["butter"],
            "error": COLORS["rose"],
        }
        self.dot.itemconfigure(
            self.dot_item, fill=dot_colors.get(state, COLORS["muted_light"])
        )

        titles = {
            "stopped": "Academy is stopped",
            "starting": "Starting Academy…",
            "running": "Academy is running",
            "external": "Academy is already running",
            "stopping": "Stopping Academy…",
            "error": "Academy could not start",
        }
        details = {
            "stopped": "Start the local server to open your 12-week learning workspace.",
            "starting": f"Launching the local server on {HOST}:{self.controller.port}…",
            "running": f"Ready at {self.controller.base_url}. Open it again in your default browser at any time.",
            "external": f"A local GSoC Academy server is already responding at {self.controller.base_url}. It was started outside this launcher, so Stop is disabled.",
            "stopping": "Closing the local server cleanly.",
            "error": "The local server could not be started. Review the message below and try again.",
        }
        self.status_title.configure(text=titles[state])
        self.status_detail.configure(text=details[state])

        if state == "starting":
            self.open_button.configure(text="Starting…", state="disabled")
            self.stop_button.configure(state="disabled")
        elif state == "running":
            self.open_button.configure(text="Open in Browser", state="normal")
            self.stop_button.configure(state="normal")
        elif state == "external":
            self.open_button.configure(text="Open in Browser", state="normal")
            self.stop_button.configure(state="disabled")
        elif state == "stopping":
            self.open_button.configure(text="Stopping…", state="disabled")
            self.stop_button.configure(state="disabled")
        elif state == "error":
            self.open_button.configure(text="Try Again", state="normal")
            self.stop_button.configure(state="disabled")
        else:
            self.open_button.configure(text="Start & Open Academy", state="normal")
            self.stop_button.configure(state="disabled")

        active_browser = state in ("running", "external")
        self.browser_link.configure(
            fg=COLORS["sage"] if active_browser else COLORS["muted_light"],
            cursor="hand2" if active_browser else "arrow",
        )

        if state in ("starting", "stopping"):
            self.progress.pack(fill="x", pady=(12, 0))
            self.progress.start(12)
        else:
            self.progress.stop()
            self.progress.pack_forget()

        if state == "error":
            self.error_box.configure(state="normal")
            self.error_box.delete("1.0", "end")
            self.error_box.insert("1.0", self.error_text or "Unknown startup error.")
            self.error_box.configure(state="disabled")
            self.error_box.pack(fill="x", pady=(12, 0))
            if self.controller.log_path.is_file():
                self.log_button.pack(anchor="w", pady=(8, 0))
            else:
                self.log_button.pack_forget()
        else:
            self.error_box.pack_forget()
            self.log_button.pack_forget()

        expanded = state == "error"
        if expanded != self._expanded:
            self._expanded = expanded
            self._apply_window_geometry(expanded=expanded)
            self.root.update_idletasks()

    def _drain_events(self) -> None:
        if self.closing:
            return
        try:
            while True:
                event, payload = self.events.get_nowait()
                self._handle_event(event, payload)
        except queue.Empty:
            pass
        self.root.after(80, self._drain_events)

    def _handle_event(self, event: str, payload: str | None) -> None:
        if event == "started":
            self.starting = False
            self.worker_thread = None
            if payload == "already_running":
                self._set_state("external")
            else:
                self._set_state("running")
            if self.auto_open_browser:
                self.open_academy()
        elif event == "error":
            self.starting = False
            self.worker_thread = None
            self.error_text = payload or "Unknown startup error."
            self._set_state("error")
        elif event == "cancelled":
            self.starting = False
            self.worker_thread = None
            if not self.closing:
                self._set_state("stopped")
        elif event == "stopped":
            self.stopping = False
            self.stop_thread = None
            if not self.closing:
                self._set_state("stopped")

    def start_academy(self) -> None:
        if self.closing or self.starting or self.stopping:
            return
        if self.controller.is_managed_running():
            self._set_state("running")
            self.open_academy()
            return

        self.starting = True
        self.error_text = ""
        self.cancel_event.clear()
        self._set_state("starting")

        def work() -> None:
            try:
                result = self.controller.start(cancel_event=self.cancel_event)
            except LauncherCancelled:
                self.events.put(("cancelled", None))
            except LauncherError as exc:
                self.events.put(("error", str(exc)))
            except Exception as exc:  # defensive: keep the window usable
                self.events.put(
                    ("error", f"Unexpected error while starting the server: {exc}")
                )
            else:
                self.events.put(("started", result))

        self.worker_thread = threading.Thread(
            target=work, name="gsoc-academy-start", daemon=True
        )
        self.worker_thread.start()

    def stop_academy(self) -> None:
        if self.closing or self.starting or self.stopping:
            return
        if not self.controller.is_managed_running():
            self._set_state("external" if self.state == "external" else "stopped")
            return

        self.stopping = True
        self._set_state("stopping")

        def work() -> None:
            self.controller.stop()
            self.events.put(("stopped", None))

        self.stop_thread = threading.Thread(
            target=work, name="gsoc-academy-stop", daemon=True
        )
        self.stop_thread.start()

    def open_academy(self) -> None:
        if self.state not in ("running", "external"):
            return
        url = self.controller.base_url
        try:
            opened = webbrowser.open(url, new=2)
        except Exception:
            opened = False
        if not opened and self.state == "running":
            self.status_detail.configure(
                text=(
                    "Could not open the default browser automatically. "
                    f"Visit {url} manually."
                )
            )

    def on_open_clicked(self) -> None:
        if self.state in ("running", "external"):
            self.open_academy()
        elif self.state in ("stopped", "error"):
            self.start_academy()

    def open_log(self) -> None:
        path = self.controller.log_path
        if not path.is_file():
            return
        try:
            if os.name == "nt":
                os.startfile(str(path))  # type: ignore[attr-defined]
            else:
                webbrowser.open(path.as_uri())
        except OSError:
            pass

    def _monitor_server(self) -> None:
        if self.closing:
            return
        if self.state == "running" and self.controller.process is not None:
            returncode = self.controller.process.poll()
            if returncode is not None:
                tail = self.controller.read_log_tail()
                self.controller.stop()
                message = (
                    "The local server stopped unexpectedly "
                    f"(exit code {returncode})."
                )
                if tail:
                    message += f"\n\nLast server output:\n{tail}"
                self.error_text = message
                self._set_state("error")
        elif self.state == "external":
            if self.controller.probe(timeout=0.4) is not ServerState.ACADEMY:
                self._set_state("stopped")
        self.root.after(1800, self._monitor_server)

    def on_close(self) -> None:
        if self.closing:
            return
        self.closing = True
        self.cancel_event.set()
        for thread in (self.worker_thread, self.stop_thread):
            if thread is not None and thread.is_alive():
                thread.join(timeout=3.0)
        self.controller.stop()
        try:
            self.root.destroy()
        except tk.TclError:
            pass


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="GSoC Academy desktop launcher")
    parser.add_argument(
        "--check",
        action="store_true",
        help="Verify the installation and exit without opening a window.",
    )
    parser.add_argument(
        "--no-browser",
        action="store_true",
        help="Do not open the default browser automatically.",
    )
    parser.add_argument(
        "--no-auto-start",
        action="store_true",
        help="Wait for the Start button instead of starting automatically.",
    )
    args = parser.parse_args(argv)

    if args.check:
        return run_installation_check()

    root = tk.Tk()
    AcademyLauncher(
        root,
        auto_start=not args.no_auto_start,
        open_browser=not args.no_browser,
    )
    root.mainloop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
