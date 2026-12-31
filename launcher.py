"""Windows launcher and interactive setup for the LUMORA cloud workspace."""

from __future__ import annotations

import argparse
import queue
import subprocess
import threading
import tkinter as tk
import webbrowser
from pathlib import Path
from tkinter import ttk

PROJECT_ROOT = Path(__file__).resolve().parent
RAILWAY_URL = "https://open-source-prepv-production.up.railway.app"
BRAND_DIR = PROJECT_ROOT / "academy" / "static" / "brand"
ICON_ICO = BRAND_DIR / "favicon.ico"
ICON_PNG = BRAND_DIR / "icon-80.png"
SETUP = PROJECT_ROOT / "setup_windows.ps1"
INK, TEAL, MUTED = "#071B3A", "#087577", "#50647D"
WHITE, SKY, RED = "#FFFFFF", "#EDF6F9", "#AC3645"
STEPS = ("Python environment", "Required packages", "Launcher check", "Desktop shortcut")


def run_setup(desktop_dir: str, events: queue.Queue) -> None:
    """Keep PowerShell and pip off Tk's event loop. Only the UI thread touches widgets."""
    command = ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(SETUP)]
    if desktop_dir:
        command.extend(["-DesktopDir", desktop_dir])
    try:
        with subprocess.Popen(
            command, cwd=PROJECT_ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            encoding="utf-8", errors="replace", creationflags=subprocess.CREATE_NO_WINDOW,
        ) as process:
            for line in process.stdout:
                events.put(("line", line.rstrip()))
            events.put(("exit", process.wait()))
    except OSError as exc:
        events.put(("line", str(exc)))
        events.put(("exit", 1))


def draw_horizon(canvas: tk.Canvas, width: int) -> None:
    """Anchor the illustration to the right as Windows text scaling changes."""
    canvas.delete("landscape")
    def points(*coords):
        return [v + width - 280 if i % 2 == 0 else v for i, v in enumerate(coords)]

    canvas.create_oval(*points(155, 24, 217, 86), fill="#FFB842", outline="", tags="landscape")
    for color, ridge in [
        ("#C1E4E6", (0, 108, 100, 53, 145, 74, 221, 45, 280, 75)),
        ("#55B6B3", (22, 108, 86, 82, 145, 96, 222, 62, 280, 50)),
        ("#096B7E", (68, 108, 117, 88, 202, 78, 250, 88, 280, 73)),
        ("#102F50", (125, 108, 198, 94, 237, 97, 280, 84)),
    ]:
        canvas.create_polygon(*points(*ridge, 280, 110), fill=color, outline="", tags="landscape")
    canvas.create_line(*points(180, 108, 210, 97, 159, 92, 184, 83),
                       smooth=True, fill="#FFDF95", width=3, tags="landscape")


class AcademyLauncher:
    def __init__(self, root: tk.Tk, *, auto_open: bool = True, setup: bool = False,
                 desktop_dir: str = "") -> None:
        self.root = root
        self.desktop_dir = desktop_dir
        self.running = False
        self.pending_open = None
        root.title("LUMORA Setup" if setup else "LUMORA")
        root.configure(bg=WHITE)
        root.resizable(False, False)
        root.protocol("WM_DELETE_WINDOW", self.on_close)
        root.bind("<Escape>", lambda _: self.on_close())
        if ICON_ICO.exists():
            root.iconbitmap(default=str(ICON_ICO))
        style = ttk.Style(root)
        style.theme_use("clam")
        for name, bg, fg, hover in [("Main", TEAL, WHITE, "#055C60"),
                                    ("Quiet", SKY, INK, "#DCECEF")]:
            style.configure(name + ".TButton", background=bg, foreground=fg, padding=(18, 10),
                            font=("Segoe UI", 10, "bold"), borderwidth=0, focuscolor=fg)
            style.map(name + ".TButton", background=[("disabled", "#DCE5ED"), ("active", hover)],
                      foreground=[("disabled", MUTED)])
        style.configure("TProgressbar", background=TEAL, troughcolor=SKY, borderwidth=0,
                        lightcolor=TEAL, darkcolor=TEAL, thickness=7)
        header = tk.Canvas(root, width=530, height=108, highlightthickness=0, bg=SKY)
        header.pack(fill="x")
        header.bind("<Configure>", lambda e: draw_horizon(header, e.width))
        self.logo = tk.PhotoImage(file=str(ICON_PNG)).subsample(2)
        header.create_image(48, 53, image=self.logo)
        header.create_text(80, 53, anchor="w", text="LUMORA", fill=INK,
                           font=("Segoe UI", 18, "bold"))
        self.body = tk.Frame(root, bg=WHITE, padx=30, pady=23)
        self.body.pack(fill="x")
        self.label("WINDOWS SETUP" if setup else "CLOUD WORKSPACE", 9, TEAL, True)
        self.title = self.label("Set up LUMORA" if setup else "Open your workspace", 19, INK, True)
        self.status = self.label(
            "Prepare this folder and add a shortcut to your desktop." if setup else
            "Your dashboard opens in your default browser.", 10, MUTED)
        self.actions = tk.Frame(self.body, bg=WHITE)
        self.actions.pack(side="bottom", fill="x", pady=(22, 0))
        self.primary = ttk.Button(self.actions, style="Main.TButton", text="Open LUMORA",
                                  command=self.open_academy)
        self.primary.pack(side="right")
        self.secondary = ttk.Button(self.actions, style="Quiet.TButton", text="Copy link",
                                    command=self.copy_link)
        self.secondary.pack(side="left")
        if setup:
            self.setup_panel()
        else:
            self.label(RAILWAY_URL, 9, TEAL)
            if auto_open:
                self.pending_open = root.after(250, self.open_academy)
        self.primary.focus_set()
        root.update_idletasks()
        x = max(0, (root.winfo_screenwidth() - root.winfo_reqwidth()) // 2)
        y = max(0, (root.winfo_screenheight() - root.winfo_reqheight()) // 3)
        root.geometry(f"+{x}+{y}")

    def label(self, text, size, color, bold=False):
        item = tk.Label(self.body, bg=WHITE, fg=color, text=text, justify="left",
                        wraplength=470, font=("Segoe UI", size, "bold" if bold else "normal"))
        item.pack(anchor="w", pady=2)
        return item

    def setup_panel(self):
        self.bar = ttk.Progressbar(self.body, maximum=len(STEPS))
        self.bar.pack(fill="x", pady=(18, 10))
        self.rows = [self.label("", 10, MUTED) for _ in STEPS]
        self.step = 0
        self.paint_steps()
        self.log = tk.Text(self.body, height=6, width=55, wrap="word", bg=SKY, fg=INK,
                           relief="flat", padx=8, pady=6, font=("Consolas", 9), state="disabled")
        self.primary.configure(text="Start setup", command=self.start)
        self.secondary.configure(text="Show details", command=self.toggle_log)
        self.append_log(f"Project folder: {PROJECT_ROOT}")

    def toggle_log(self):
        if self.log.winfo_manager():
            self.log.pack_forget()
            self.secondary.configure(text="Show details")
        else:
            self.log.pack(fill="x", pady=(10, 0))
            self.secondary.configure(text="Hide details")
            self.log.see("end")

    def append_log(self, line):
        self.log.configure(state="normal")
        self.log.insert("end", line + "\n")
        self.log.see("end")
        self.log.configure(state="disabled")

    def paint_steps(self, failed=False):
        self.bar["value"] = self.step
        for i, (row, name) in enumerate(zip(self.rows, STEPS)):
            mark, color = f"{i+1:02}", MUTED
            if i < self.step:
                mark, color = "✓", TEAL
            elif i == self.step and (failed or self.running):
                mark, color = ("×", RED) if failed else ("›", INK)
            row.configure(text=f"{mark}    {name}", fg=color)

    def start(self):
        if self.running:
            return
        self.running = True
        self.step = 0
        self.paint_steps()
        self.primary.configure(state="disabled", text="Installing…")
        self.title.configure(text="Setting up LUMORA")
        self.status.configure(text="Checking your project files…", fg=MUTED)
        self.started_steps = 0
        self.events = queue.Queue()
        threading.Thread(target=run_setup, args=(self.desktop_dir, self.events), daemon=True).start()
        self.root.after(80, self.poll)

    def poll(self):
        try:
            while True:
                kind, value = self.events.get_nowait()
                if kind == "exit":
                    self.finish(value)
                    return
                self.append_log(value)
                if value.startswith("==> "):
                    self.status.configure(text=value[4:] + "…")
                    self.step = min(self.started_steps, len(STEPS) - 1)
                    self.started_steps += 1
                    self.paint_steps()
        except queue.Empty:
            self.root.after(80, self.poll)

    def finish(self, code):
        self.running = False
        self.primary.configure(state="normal")
        if code:
            self.title.configure(text="Setup failed")
            self.status.configure(text="Check the details below, fix the issue and try again.", fg=RED)
            self.primary.configure(text="Retry setup")
            if not self.log.winfo_manager():
                self.toggle_log()
        else:
            self.step = len(STEPS)
            self.title.configure(text="LUMORA is ready")
            self.status.configure(text="Your shortcut is ready. Keep this project folder in place.")
            self.primary.configure(text="Open LUMORA", command=self.open_academy)
        self.paint_steps(failed=bool(code))

    def copy_link(self):
        self.root.clipboard_clear()
        self.root.clipboard_append(RAILWAY_URL)
        self.status.configure(text="Link copied. Paste it into your browser.", fg=TEAL)

    def open_academy(self) -> None:
        if self.pending_open:
            self.root.after_cancel(self.pending_open)
            self.pending_open = None
        try:
            opened = webbrowser.open(RAILWAY_URL, new=2)
        except Exception:
            opened = False
        if opened:
            self.title.configure(text="Check your browser")
            self.status.configure(text="You can close this window and keep studying.", fg=MUTED)
            self.primary.configure(text="Open again")
        else:
            self._show_error(f"Could not open your browser. Visit {RAILWAY_URL} manually.")

    def _show_error(self, message: str) -> None:
        self.title.configure(text="Browser unavailable")
        self.status.configure(text=message, fg=RED)
        self.primary.configure(text="Try again")

    def on_close(self) -> None:
        if self.running:
            self.status.configure(text="Please wait for setup to finish before closing.")
            return
        self.root.destroy()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="LUMORA desktop launcher")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--no-browser", action="store_true")
    mode.add_argument("--check", action="store_true", help="Verify the launcher without opening a browser.")
    mode.add_argument("--setup", action="store_true")
    parser.add_argument("--desktop-dir", default="")
    args = parser.parse_args(argv)
    root = tk.Tk()
    if args.check:
        root.withdraw()
        AcademyLauncher(root, auto_open=False)
        root.destroy()
        return 0
    if args.setup:
        AcademyLauncher(root, setup=True, desktop_dir=args.desktop_dir)
    else:
        AcademyLauncher(root, auto_open=not args.no_browser)
    root.mainloop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
