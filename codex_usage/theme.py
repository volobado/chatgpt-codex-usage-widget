"""
Look and feel: palette, the star-field title bar, the horizon line, gauge bars,
and a one-instance lock.

Taken from Lagrange (https://github.com/volobado/antigravity-gemini-usage-widget,
MIT, same author) so that this widget looks like its sibling and still runs on
its own with nothing but the standard library.
"""

from __future__ import annotations

import contextlib
import os
import random
import socket
import threading
import tkinter as tk

VOID = "#05070e"          # the window ground
BG = "#080c15"
CARD = "#0d1420"
CARD_ACTIVE = "#111b2c"
BORDER = "#1b2740"
GRID = "#152441"          # meter track ticks, hairlines
TRACK = "#111a2b"

TEXT = "#dce8f5"
MUTED = "#7b8aa6"
DIM = "#4b5a75"

NEON = "#3df5a7"          # matrix green — healthy
CYAN = "#4fd8ff"          # the AI accent — active, selected
VIOLET = "#a476ff"        # deep space — context, secondary readings
AMBER = "#ffc46b"
RED = "#ff6b7d"

ACCENT = CYAN
STAR = "#25406b"

F_BRAND = ("Consolas", 10, "bold")
F_TITLE = ("Segoe UI Semibold", 9)
F_MAIN = ("Segoe UI", 9)
F_SMALL = ("Segoe UI", 8)
F_TINY = ("Segoe UI", 7)
F_MAIL = ("Segoe UI Semibold", 10)
F_BIG = ("Consolas", 15, "bold")
F_MONO = ("Consolas", 8)


def _rgb(colour: str) -> tuple[int, int, int]:
    return int(colour[1:3], 16), int(colour[3:5], 16), int(colour[5:7], 16)


def mix(first: str, second: str, amount: float) -> str:
    """`first` shaded towards `second`; amount 0 → first, 1 → second."""
    amount = max(0.0, min(1.0, amount))
    channels = (round(x + (y - x) * amount)
                for x, y in zip(_rgb(first), _rgb(second), strict=True))
    return "#" + "".join(f"{value:02x}" for value in channels)


def bar_color(fraction: float) -> str:
    if fraction > 0.5:
        return NEON
    if fraction > 0.2:
        return AMBER
    return RED


def effects_on() -> bool:
    """Animation on unless CODEX_USAGE_EFFECTS=0."""
    return os.environ.get("CODEX_USAGE_EFFECTS", "1") != "0"


class Singleton:
    """
    A lock held on a loopback port.

    Launching the widget twice should not open two windows and two tray icons,
    so the second run pokes the first, which shows itself, and exits.
    """

    def __init__(self, port: int, on_raise=None):
        self.port = port
        self.on_raise = on_raise
        self._sock: socket.socket | None = None

    def acquire(self) -> bool:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            sock.bind(("127.0.0.1", self.port))
        except OSError:
            sock.close()
            return False
        sock.listen(4)
        self._sock = sock
        threading.Thread(target=self._serve, daemon=True).start()
        return True

    def _serve(self):
        while True:
            try:
                conn, _ = self._sock.accept()
                conn.close()
                if self.on_raise:
                    self.on_raise()
            except OSError:
                return

    def poke(self) -> None:
        try:
            with socket.create_connection(("127.0.0.1", self.port), timeout=2):
                pass
        except OSError:
            pass


class Starfield(tk.Canvas):
    """
    The title bar's backdrop: a slow star field with a scan line crossing it.

    Deliberately quiet. A widget that lives above someone's editor all day has
    no business flickering, so the stars only breathe — a handful redrawn a
    shade brighter or dimmer every second and a half — and the scan sweep runs
    once every twelve seconds, taking two of them to cross. With CODEX_USAGE_EFFECTS=0
    the field is drawn once and never animated at all.
    """

    STARS = 26
    BREATH_MS = 1500
    SWEEP_EVERY_MS = 12000
    SWEEP_STEP_MS = 40

    def __init__(self, master, height: int = 32, title: tuple[str, ...] = (),
                 subtitle: tuple[str, ...] = ()):
        # width=1: a Tk canvas asks for 378 pixels by default, which would set
        # the floor for the whole window and make compact mode anything but.
        super().__init__(master, bg=VOID, width=1, height=height,
                         highlightthickness=0, bd=0)
        self._title = title
        self._subtitle = subtitle
        self._stars: list[tuple[int, float]] = []
        self._sweep: list[int] = []
        self._timers: list[str] = []
        self._animated = effects_on()
        self.bind("<Configure>", lambda _e: self._paint())
        if self._animated:
            self._later(self.BREATH_MS, self._breathe)
            self._later(self.SWEEP_EVERY_MS, self._sweep_once)

    # A canvas that outlives its window would keep the whole widget alive; every
    # callback re-checks existence instead of trusting the schedule.
    def _later(self, delay: int, call):
        with contextlib.suppress(tk.TclError):
            self._timers.append(self.after(delay, call))

    def _paint(self):
        with contextlib.suppress(tk.TclError):
            self.delete("star")
            self.delete("brand")
            width = max(self.winfo_width(), 1)
            height = max(self.winfo_height(), 1)
            self._stars.clear()
            rng = random.Random(0x1A67)  # same sky every launch — no twitching
            for _ in range(self.STARS):
                x = rng.randrange(2, max(3, width - 2))
                y = rng.randrange(2, max(3, height - 2))
                weight = rng.random()
                size = 1 if weight < 0.75 else 2
                colour = mix(VOID, STAR, 0.35 + weight * 0.65)
                item = self.create_oval(x, y, x + size, y + size, fill=colour,
                                        outline="", tags="star")
                self._stars.append((item, weight))

            if self._title:
                # The name drawn twice, a pixel apart: the lower copy in dim
                # green reads as a glow behind the letters. On the canvas rather
                # than in a label, because a label would bring an opaque
                # rectangle and paint out the sky it is standing in.
                #
                # A spaced-out wordmark is wide, and compact mode is not, so the
                # name comes as candidates: the widest that fits is kept, and
                # each one is measured rather than guessed at.
                middle = height // 2
                mark = None
                for text in self._title:
                    glow = self.create_text(13, middle + 1, text=text, anchor="w",
                                            fill=mix(VOID, NEON, 0.7), font=F_BRAND,
                                            tags="brand")
                    mark = self.create_text(12, middle, text=text, anchor="w",
                                            fill=TEXT, font=F_BRAND, tags="brand")
                    if self.bbox(mark)[2] <= width - 6:
                        break
                    self.delete(glow)
                    self.delete(mark)
                    mark = None
                if mark is None:
                    return
                # What this widget is. Measured rather than estimated: each
                # candidate is drawn, and dropped again if its right edge lands
                # past the canvas — the longest one that fits stays, and in
                # compact, where the wordmark and the buttons are all the room
                # there is, none of them do.
                start = self.bbox(mark)[2] + 9
                for text in self._subtitle:
                    item = self.create_text(start, middle + 1, text=text, anchor="w",
                                            fill=mix(VOID, MUTED, 0.85), font=F_TINY,
                                            tags="brand")
                    if self.bbox(item)[2] <= width - 6:
                        break
                    self.delete(item)

    def _breathe(self):
        if not self.winfo_exists():
            return
        rng = random.Random()
        for item, weight in rng.sample(self._stars, min(6, len(self._stars))):
            shade = 0.3 + weight * 0.7 * rng.uniform(0.5, 1.15)
            with contextlib.suppress(tk.TclError):
                self.itemconfigure(item, fill=mix(VOID, STAR, min(shade, 1.0)))
        self._later(self.BREATH_MS, self._breathe)

    def _sweep_once(self, x: int | None = None):
        """One pale band travelling left to right, then gone."""
        if not self.winfo_exists():
            return
        width = max(self.winfo_width(), 1)
        height = max(self.winfo_height(), 1)
        if x is None:
            x = -30
            for item in self._sweep:
                with contextlib.suppress(tk.TclError):
                    self.delete(item)
            self._sweep = [
                self.create_line(0, 0, 0, height, fill=mix(VOID, CYAN, 0.05 + 0.10 * i),
                                 width=6)
                for i in range(4)
            ]
        if x > width + 30:
            for item in self._sweep:
                with contextlib.suppress(tk.TclError):
                    self.delete(item)
            self._sweep = []
            self._later(self.SWEEP_EVERY_MS, self._sweep_once)
            return
        for index, item in enumerate(self._sweep):
            position = x - index * 6
            with contextlib.suppress(tk.TclError):
                self.coords(item, position, 0, position, height)
        self._later(self.SWEEP_STEP_MS, lambda: self._sweep_once(x + 9))

    def stop(self):
        for timer in self._timers:
            with contextlib.suppress(tk.TclError):
                self.after_cancel(timer)
        self._timers.clear()


class Horizon(tk.Canvas):
    """
    The hairline under the title bar: green to cyan to violet, left to right.

    It doubles as the widget's heartbeat — `flash()` brightens it for a moment
    when new figures arrive, which is the whole feedback anyone needs that the
    numbers on screen are the ones Google just gave.
    """

    def __init__(self, master, height: int = 2):
        super().__init__(master, bg=VOID, width=1, height=height,
                         highlightthickness=0, bd=0)
        self._segments: list[tuple[int, str]] = []
        self._timer: str | None = None
        self.bind("<Configure>", lambda _e: self._paint())

    def _paint(self, boost: float = 0.0):
        with contextlib.suppress(tk.TclError):
            self.delete("all")
            self._segments.clear()
            width = max(self.winfo_width(), 1)
            height = max(self.winfo_height(), 1)
            steps = max(width // 4, 8)
            for index in range(steps):
                position = index / (steps - 1 or 1)
                # Two stops: green→cyan over the first half, cyan→violet after.
                if position < 0.5:
                    hue = mix(NEON, CYAN, position * 2)
                else:
                    hue = mix(CYAN, VIOLET, (position - 0.5) * 2)
                shade = mix(VOID, hue, 0.42 + boost)
                # Both edges come off the same formula, and the right one
                # overshoots by a pixel — mismatched rounding leaves gaps and
                # the line reads as a dotted rule instead of a horizon.
                x0 = round(index / steps * width)
                x1 = round((index + 1) / steps * width) + 1
                self._segments.append(
                    (self.create_rectangle(x0, 0, x1, height, fill=shade, outline=""), hue))

    def flash(self):
        if not effects_on() or not self.winfo_exists():
            return
        self._paint(boost=0.5)
        if self._timer:
            with contextlib.suppress(tk.TclError):
                self.after_cancel(self._timer)
        self._timer = self.after(650, self._paint)


class Bar(tk.Canvas):
    """
    A quota meter: gridded track, gradient fill, a brighter head.

    Drawn rather than packed out of frames because the gradient is the point —
    the eye reads a bar that fades towards its tip as a level, not as a block,
    and the ticks behind it give the level a scale to sit against.
    """

    def __init__(self, master, width=118, height=8, bg=CARD):
        super().__init__(master, width=width, height=height, bg=bg,
                         highlightthickness=0, bd=0)
        self._width, self._height = width, height
        self._fraction: float | None = None
        # Repaint at whatever width the packer ends up giving: a meter that
        # keeps its requested width while the window is dragged wider leaves a
        # gap where the level should be.
        self.bind("<Configure>", lambda _e: self._paint())
        self._paint()

    def _paint(self):
        with contextlib.suppress(tk.TclError):
            self.delete("all")
            height = self.winfo_height() if self.winfo_height() > 1 else self._height
            width = self.winfo_width() if self.winfo_width() > 1 else self._width
            self.create_rectangle(0, 0, width, height, fill=TRACK, outline="")
            for x in range(0, width, 11):  # the scale behind the level
                self.create_line(x, 1, x, height - 1, fill=GRID)

            fraction = self._fraction
            if fraction is None:
                return
            filled = round(width * max(0.0, min(1.0, fraction)))
            if filled < 2:
                return
            base = bar_color(fraction)
            tip = mix(base, "#ffffff", 0.45)
            steps = max(filled // 3, 6)
            for index in range(steps):
                x0 = round(index / steps * filled)
                x1 = round((index + 1) / steps * filled) + 1
                self.create_rectangle(x0, 0, x1, height,
                                      fill=mix(base, tip, index / (steps - 1 or 1)),
                                      outline="")
            # The head: a bright cap, so the level has an edge to land on.
            self.create_rectangle(max(filled - 2, 0), 0, filled, height,
                                  fill=mix(tip, "#ffffff", 0.35), outline="")

    def set(self, fraction: float | None):
        # A sliver reads worse than nothing at all.
        self._fraction = None if fraction is None or fraction <= 0.012 else fraction
        self._paint()
