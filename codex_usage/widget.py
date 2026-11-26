"""The window: one card with the limit windows, tokens and context, plus a tray icon."""

from __future__ import annotations

import argparse
from datetime import datetime
import json
import os
from pathlib import Path
import queue
import threading
import tkinter as tk

from . import __version__, chrome, theme, tray
from .i18n import set_language, t
from .source import read_account, recent_tokens

SINGLETON_PORT = 52721
REFRESH_MS = 60_000
WIDTH_FULL, WIDTH_COMPACT = 330, 268
STATE = Path(os.environ.get("APPDATA") or Path.home()) / "codex-usage-widget" / "ui.json"


def period(minutes):
    if not minutes:
        return t("limit")
    if minutes % 1440 == 0:
        return t("days", n=minutes / 1440)
    if minutes % 60 == 0:
        return t("hours", n=minutes / 60)
    return t("minutes", n=minutes)


def quota_windows(response):
    """(label, percent left, reset unix time) for every window Codex reports."""
    default = response.get("rateLimits") or {}
    limits = response.get("rateLimitsByLimitId") or {}
    if default.get("limitId") not in limits:
        limits = {default.get("limitId") or "codex": default, **limits}
    for key, limit in limits.items():
        name = limit.get("limitName") or ("Codex" if key == "codex" else key)
        for slot in ("primary", "secondary"):
            window = limit.get(slot)
            if not window or window.get("usedPercent") is None:
                continue
            remaining = min(100, max(0, 100 - window["usedPercent"]))
            yield (f"{name} · {period(window.get('windowDurationMins'))}",
                   remaining, window.get("resetsAt"))


def load_state():
    try:
        return json.loads(STATE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def save_state(state):
    try:
        STATE.parent.mkdir(parents=True, exist_ok=True)
        STATE.write_text(json.dumps(state), encoding="utf-8")
    except OSError:
        pass


class Widget:
    def __init__(self, root):
        self.root = root
        self.events = queue.Queue()
        state = load_state()
        self.compact = bool(state.get("compact"))
        self.pinned = state.get("pinned", True)
        self.busy = False
        self.data = None
        self.error = ""
        self.updated_at = ""
        root.title("ChatGPT · Codex")
        root.overrideredirect(True)
        root.geometry(f"+{self.clamp_x(state.get('x', 40))}+{self.clamp_y(state.get('y', 60))}")
        root.attributes("-topmost", self.pinned)
        root.configure(bg=theme.BORDER, padx=1, pady=1)
        root.protocol("WM_DELETE_WINDOW", self.close)
        self.tray = tray.Tray(self.events.put, {
            "show": t("show"), "pin": t("pin"), "refresh": t("refresh"), "quit": t("quit"),
        })
        self.has_tray = self.tray.start()
        self.tray.set_pinned(self.pinned)
        self.tray.update(None, theme.CYAN, "ChatGPT Codex Usage")

        header = tk.Frame(root, bg=theme.VOID, height=32)
        header.pack(fill="x")
        header.pack_propagate(False)
        sky = theme.Starfield(header, height=32, title=("CHATGPT", "CHATGPT", "GPT"),
                              subtitle=("CODEX USAGE", "CODEX"))
        sky.pack(side="left", fill="both", expand=True)
        sky.bind("<Button-1>", self.drag_start)
        sky.bind("<B1-Motion>", self.drag_move)
        sky.bind("<ButtonRelease-1>", lambda _e: self.remember())
        buttons = [("✕", self.close), ("▭", self.toggle_compact), ("📌", self.toggle_pin)]
        if self.has_tray:
            buttons.insert(1, ("—", root.withdraw))
        for text, command in buttons:
            tk.Button(header, text=text, command=command, bg=theme.VOID, fg=theme.MUTED,
                      activebackground=theme.CARD, activeforeground=theme.CYAN, bd=0,
                      padx=6, font=theme.F_MAIN, cursor="hand2").pack(side="right", fill="y")
        self.horizon = theme.Horizon(root)
        self.horizon.pack(fill="x")
        self.body = tk.Frame(root, bg=theme.BG, padx=8, pady=8)
        self.body.pack(fill="both", expand=True)
        self.render()
        self.refresh()
        root.after(150, self.drain)
        root.after(REFRESH_MS, self.auto_refresh)

    # Never come back off-screen after a monitor was unplugged.
    def clamp_x(self, x):
        return max(0, min(int(x), self.root.winfo_screenwidth() - WIDTH_COMPACT))

    def clamp_y(self, y):
        return max(0, min(int(y), self.root.winfo_screenheight() - 120))

    def remember(self):
        save_state({"x": self.root.winfo_x(), "y": self.root.winfo_y(),
                    "compact": self.compact, "pinned": self.pinned})

    def drag_start(self, event):
        self.drag_offset = (event.x_root - self.root.winfo_x(),
                            event.y_root - self.root.winfo_y())

    def drag_move(self, event):
        x, y = self.drag_offset
        self.root.geometry(f"+{event.x_root - x}+{event.y_root - y}")

    def toggle_pin(self):
        self.pinned = not self.pinned
        self.root.attributes("-topmost", self.pinned)
        self.tray.set_pinned(self.pinned)
        self.remember()

    def toggle_compact(self):
        self.compact = not self.compact
        self.render()
        self.remember()

    def show(self):
        self.root.deiconify()
        self.root.lift()

    def close(self):
        self.remember()
        self.tray.stop()
        self.root.destroy()

    def refresh(self):
        if self.busy:
            return
        self.busy = True
        self.status.configure(text=t("updating"), fg=theme.MUTED)
        threading.Thread(target=self.fetch, daemon=True).start()

    def fetch(self):
        # Every failure has to reach the window: an exception that kills this
        # thread silently would leave `busy` set and the widget frozen for good.
        try:
            account, response = read_account()
            windows = list(quota_windows(response))
        except Exception as error:
            self.events.put(("error", str(error) or type(error).__name__))
            return
        try:
            tokens = recent_tokens()
        except (OSError, ValueError, KeyError):
            tokens = {}
        self.events.put(("data", (account, windows, tokens)))

    def auto_refresh(self):
        self.refresh()
        self.root.after(REFRESH_MS, self.auto_refresh)

    def drain(self):
        actions = {"show": self.show, "pin": self.toggle_pin,
                   "refresh": self.refresh, "quit": self.close}
        while not self.events.empty():
            event = self.events.get_nowait()
            if isinstance(event, str):
                actions[event]()
                if event == "quit":
                    return
                continue
            kind, value = event
            self.busy = False
            if kind == "data":
                self.data = value
                self.error = ""
                self.updated_at = datetime.now().strftime("%H:%M")
                self.horizon.flash()
            else:
                self.error = value
            self.render()
        self.root.after(150, self.drain)

    def label(self, parent, text, fg=theme.MUTED, font=theme.F_MAIN):
        width = WIDTH_COMPACT if self.compact else WIDTH_FULL
        label = tk.Label(parent, text=text, fg=fg, bg=parent["bg"], font=font,
                         anchor="w", justify="left", wraplength=width - 40)
        label.pack(fill="x")
        return label

    def render(self):
        for child in self.body.winfo_children():
            child.destroy()
        card = tk.Frame(self.body, bg=theme.CARD, padx=10, pady=8,
                        highlightbackground=theme.BORDER, highlightthickness=1)
        card.pack(fill="x")
        account, windows, tokens = self.data or ({}, [], {})
        title = (account.get("planType") or "").title() if self.compact else account.get("email")
        self.label(card, title or "Codex", theme.TEXT, theme.F_MAIL)
        if self.compact and windows:
            tightest = min(window[1] for window in windows)
            self.label(card, f"{tightest:g}%", theme.bar_color(tightest / 100), theme.F_BIG)
        for name, remaining, reset in windows:
            reset_text = datetime.fromtimestamp(reset).strftime("%d.%m %H:%M") if reset else ""
            detail = f"{remaining:g}%  ·  {reset_text}" if reset_text else f"{remaining:g}%"
            self.label(card, f"{name}   {detail}", theme.TEXT)
            bar = theme.Bar(card)
            bar.pack(fill="x", pady=(2, 6))
            bar.set(remaining / 100)
        if self.data and not windows:
            self.label(card, t("no_windows"))
        if tokens and not self.compact:
            total = tokens.get("total_token_usage") or {}
            last = tokens.get("last_token_usage") or {}
            context = tokens.get("model_context_window")
            self.label(card, t("last_session"), theme.CYAN)
            self.label(card, t("tokens", input=total.get("input_tokens", 0),
                               output=total.get("output_tokens", 0)))
            if context and last.get("total_tokens") is not None:
                used = last["total_tokens"]
                self.label(card, t("context", share=used / context, used=used, size=context),
                           theme.VIOLET)
        if self.error:
            self.tray.update(None, theme.AMBER, t("tray_error"))
        elif windows:
            fraction = min(window[1] for window in windows) / 100
            self.tray.update(fraction, theme.bar_color(fraction), t("tray_left", share=fraction))
        footer = tk.Frame(self.body, bg=theme.BG)
        footer.pack(fill="x", pady=(5, 0))
        tk.Button(footer, text="↻", command=self.refresh, bg=theme.BG, fg=theme.CYAN,
                  activebackground=theme.CARD, activeforeground=theme.TEXT,
                  bd=0, cursor="hand2").pack(side="right")
        if self.error:
            status = self.error
        elif self.busy:
            status = t("updating")
        elif self.data:
            status = t("updated", time=self.updated_at)
        else:
            status = t("loading")
        self.status = self.label(footer, status, theme.AMBER if self.error else theme.MUTED,
                                 theme.F_SMALL)
        self.root.update_idletasks()
        width = WIDTH_COMPACT if self.compact else WIDTH_FULL
        height = self.root.winfo_reqheight()
        self.root.geometry(f"{width}x{height}")
        chrome.round_window(chrome.top_level(self.root.winfo_id()), width, height)


def main(argv=None):
    parser = argparse.ArgumentParser(prog="codex-usage-widget",
                                     description="ChatGPT Codex CLI usage widget")
    parser.add_argument("--lang", choices=("en", "ru"), help="interface language")
    parser.add_argument("--version", action="version", version=__version__)
    args = parser.parse_args(argv)
    set_language(args.lang)

    widget = None
    lock = theme.Singleton(SINGLETON_PORT,
                           on_raise=lambda: widget and widget.events.put("show"))
    if not lock.acquire():
        lock.poke()  # already running: bring that window up instead of a second one
        return 0
    root = tk.Tk()
    widget = Widget(root)
    root.mainloop()
    return 0
