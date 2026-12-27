"""Lightweight Windows desktop launcher for GSoC Academy.

Run with the project's virtual-environment ``pythonw.exe`` (normally via the
desktop shortcut created by ``setup_windows.ps1``). The launcher opens the
deployed GSoC Academy cloud app in the default browser and shows a small
status window. It does not start a local server.
"""

from __future__ import annotations

import argparse
import os
import sys
import threading
import webbrowser
from pathlib import Path
from typing import Any

import tkinter as tk
from tkinter import ttk

PROJECT_ROOT = Path(__file__).resolve().parent

# Deployed GSoC Academy cloud app (Railway).
RAILWAY_URL = "https://open-source-prepv-production.up.railway.app"

ICON_ICO = PROJECT_ROOT / "assets" / "gsoc-academy.ico"
ICON_PNG = PROJECT_ROOT / "assets" / "gsoc-academy.png"
LOGO_PNG = PROJECT_ROOT / "assets" / "gsoc-academy-80.png"

WINDOW_WIDTH = 560
WINDOW_HEIGHT = 440

# Palette shared with the web frontend.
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


class LauncherError(RuntimeError):
    """A user-facing launcher failure with a clear explanation."""


def _configure_styles(style: ttk.Style) -> None:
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


class AcademyLauncher:
    """Tkinter control window for the deployed GSoC Academy cloud app."""

    def __init__(
        self,
        root: tk.Tk,
        *,
        auto_open: bool = True,
    ) -> None:
        self.root = root
        self.closing = False

        self._configure_window()
        _configure_styles(ttk.Style(self.root))
        self._build_ui()
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)
        if auto_open:
            self.root.after(250, self.open_academy)

    def _configure_window(self) -> None:
        self.root.title("GSoC Academy")
        self.root.configure(bg=COLORS["bg"])
        self.root.resizable(False, False)
        screen_width = self.root.winfo_screenwidth()
        screen_height = self.root.winfo_screenheight()
        x = max(0, (screen_width - WINDOW_WIDTH) // 2)
        y = max(20, (screen_height - WINDOW_HEIGHT) // 3)
        self.root.geometry(f"{WINDOW_WIDTH}x{WINDOW_HEIGHT}+{x}+{y}")

        if ICON_ICO.is_file():
            try:
                self.root.iconbitmap(default=str(ICON_ICO))
            except tk.TclError:
                pass
        if ICON_PNG.is_file():
            try:
                raw_icon = tk.PhotoImage(file=str(ICON_PNG))
                self.root.iconphoto(True, raw_icon)
            except tk.TclError:
                pass

    def _build_ui(self) -> None:
        bg = COLORS["bg"]
        surface = COLORS["surface"]
        outer = tk.Frame(self.root, bg=bg, padx=28, pady=22)
        outer.pack(fill="both", expand=True)

        header = tk.Frame(outer, bg=bg)
        header.pack(side="top", fill="x")
        try:
            logo = tk.PhotoImage(file=str(ICON_PNG))
            logo_label = tk.Label(header, image=logo, bg=bg)
            logo_label.image = logo
            logo_label.pack(side="left", padx=(0, 14))
        except tk.TclError:
            pass
        title_col = tk.Frame(header, bg=bg)
        title_col.pack(side="left", fill="x", expand=True)
        tk.Label(
            title_col,
            text="CLOUD LEARNING WORKSPACE",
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

        tk.Label(
            card,
            text="Open in Browser",
            font=("Segoe UI", 12, "bold"),
            bg=surface,
            fg=COLORS["ink"],
        ).pack(anchor="w")
        tk.Label(
            card,
            text=RAILWAY_URL,
            font=("Segoe UI", 9),
            bg=surface,
            fg=COLORS["muted_strong" if "muted_strong" in COLORS else COLORS["muted"]],
            wraplength=460,
        ).pack(anchor="w", pady=(6, 0))

        link = tk.Label(
            card,
            text="Open GSoC Academy →",
            font=("Segoe UI", 10, "underline"),
            bg=surface,
            fg=COLORS["sage"],
            cursor="hand2",
        )
        link.pack(anchor="w", pady=(14, 0))
        link.bind("<Button-1>", lambda _event: self.open_academy())

        footer = tk.Frame(outer, bg=bg)
        footer.pack(side="bottom", fill="x", pady=(12, 0))
        tk.Label(
            footer,
            text="Signed-in learners see their own private data via Supabase.",
            font=("Segoe UI", 9),
            bg=bg,
            fg=COLORS["muted_light"],
        ).pack(side="left")
        close_link = tk.Label(
            footer,
            text="Close",
            font=("Segoe UI", 9, "underline"),
            bg=bg,
            fg=COLORS["muted_light"],
            cursor="hand2",
        )
        close_link.pack(side="right")
        close_link.bind("<Button-1>", lambda _event: self.on_close())

        actions = tk.Frame(outer, bg=bg)
        actions.pack(side="top", fill="x", pady=(16, 0))
        actions.columnconfigure(0, weight=1)
        self.open_button = ttk.Button(
            actions,
            text="Open GSoC Academy",
            style="Primary.TButton",
            command=self.open_academy,
        )
        self.open_button.grid(row=0, column=0, sticky="ew")

    def open_academy(self) -> None:
        try:
            opened = webbrowser.open(RAILWAY_URL, new=2)
        except Exception:
            opened = False
        if not opened:
            self._show_error(
                "Could not open the default browser automatically. "
                f"Visit {RAILWAY_URL} manually."
            )

    def _show_error(self, message: str) -> None:
        top = tk.Toplevel(self.root)
        top.title("Could not open browser")
        top.configure(bg=COLORS["bg"])
        top.resizable(False, False)
        tk.Label(
            top,
            text=message,
            bg=COLORS["bg"],
            fg=COLORS["ink"],
            wraplength=360,
            justify="left",
        ).pack(padx=24, pady=18)
        tk.Button(
            top,
            text="OK",
            command=top.destroy,
            bg=COLORS["ink"],
            fg="#fffdf9",
            borderwidth=0,
            padx=16,
            pady=6,
            font=("Segoe UI", 10, "bold"),
        ).pack(pady=(0, 16))

    def on_close(self) -> None:
        self.closing = True
        try:
            self.root.destroy()
        except tk.TclError:
            pass


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="GSoC Academy desktop launcher")
    parser.add_argument(
        "--no-browser",
        action="store_true",
        help="Do not open the default browser automatically.",
    )
    args = parser.parse_args(argv)

    root = tk.Tk()
    AcademyLauncher(root, auto_open=not args.no_browser)
    root.mainloop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
