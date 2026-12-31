from __future__ import annotations

import sys
from pathlib import Path

import pytest

import launcher
from launcher import AcademyLauncher, ICON_ICO, ICON_PNG, PROJECT_ROOT, RAILWAY_URL


def _make_tk_root():
    tk = pytest.importorskip("tkinter")
    try:
        root = tk.Tk()
        root.withdraw()
        return tk, root
    except tk.TclError as exc:
        pytest.skip(f"A Tk display is not available: {exc}")


def test_launcher_uses_the_railway_deployment_url() -> None:
    assert PROJECT_ROOT == Path(launcher.__file__).resolve().parent
    assert RAILWAY_URL == "https://open-source-prepv-production.up.railway.app"


def test_launcher_icon_assets_are_valid() -> None:
    assert ICON_PNG.is_file()
    assert ICON_PNG.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"
    assert ICON_ICO.is_file()


def test_setup_check_never_opens_browser(monkeypatch):
    _, root = _make_tk_root()
    monkeypatch.setattr(launcher.tk, "Tk", lambda: root)
    monkeypatch.setattr(launcher.webbrowser, "open", lambda *a, **kw: pytest.fail("Browser opened"))
    assert launcher.main(["--check"]) == 0


def test_setup_retry_and_launch(monkeypatch, tmp_path):
    _, root = _make_tk_root()
    attempts, opened = [], []

    def worker(folder, events):
        attempts.append(folder)
        events.put(("line", "==> Checking Python"))
        events.put(("line", "==> Installing packages"))
        if len(attempts) == 1:
            events.put(("line", "Network unavailable"))
            events.put(("exit", 1))
        else:
            events.put(("line", "==> Checking launcher"))
            events.put(("line", "==> Creating shortcut"))
            events.put(("exit", 0))

    monkeypatch.setattr(launcher, "run_setup", worker)
    monkeypatch.setattr(launcher.webbrowser, "open", lambda url, new: opened.append(url) or True)
    app = AcademyLauncher(root, setup=True, desktop_dir=str(tmp_path))
    try:
        for attempt in range(2):
            app.primary.invoke()
            assert app.primary.instate(["disabled"])
            root.after(2000, root.quit)
            def wait_for_exit():
                if app.running:
                    root.after(10, wait_for_exit)
                else:
                    root.quit()
            wait_for_exit()
            root.mainloop()
            assert not app.running
            if attempt == 0:
                assert app.step == 1
                assert app.log.winfo_manager()
                assert "Network unavailable" in app.log.get("1.0", "end")
        assert app.step == len(launcher.STEPS)
        assert attempts == [str(tmp_path)] * 2
        assert not opened
        app.primary.invoke()
        assert opened == [RAILWAY_URL]
    finally:
        app.on_close()


def test_browser_open_uses_railway_url(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[tuple[str, int]] = []

    def fake_open(url: str, new: int = 0) -> bool:
        calls.append((url, new))
        return True

    monkeypatch.setattr(launcher.webbrowser, "open", fake_open)
    _tk, root = _make_tk_root()
    app = AcademyLauncher(root, auto_open=False)
    try:
        app.open_academy()
        assert calls == [(RAILWAY_URL, 2)]
    finally:
        app.on_close()


def test_browser_failure_shows_manual_url(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(launcher.webbrowser, "open", lambda _url, new=0: False)
    _tk, root = _make_tk_root()
    app = AcademyLauncher(root, auto_open=False)
    shown: list[str] = []
    monkeypatch.setattr(app, "_show_error", lambda message: shown.append(message))
    try:
        app.open_academy()
        assert len(shown) == 1
        assert RAILWAY_URL in shown[0]
    finally:
        app.on_close()


def test_main_no_browser_does_not_open_browser(monkeypatch: pytest.MonkeyPatch) -> None:
    _tk, _root = _make_tk_root()

    class FakeRoot:
        def mainloop(self) -> None:
            return None

    created: dict[str, bool] = {}

    def fake_tk() -> FakeRoot:
        created["called"] = True
        return FakeRoot()

    class FakeLauncher:
        def __init__(self, root: FakeRoot, *, auto_open: bool) -> None:
            created["auto_open"] = auto_open

    monkeypatch.setattr(launcher.tk, "Tk", fake_tk)
    monkeypatch.setattr(launcher, "AcademyLauncher", FakeLauncher)

    assert launcher.main(["--no-browser"]) == 0
    assert created == {"called": True, "auto_open": False}
