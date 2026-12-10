#!/usr/bin/env python3


from __future__ import annotations

import asyncio
import json
import math
import random
import sys
import threading
import time
import tkinter as tk
from pathlib import Path
from tkinter import ttk
from typing import Any, Callable, Dict, List, Optional, Tuple

try:
    import ctypes
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass
except Exception:
    pass

try:
    import aiohttp
    HAVE_AIOHTTP = True
except Exception:
    HAVE_AIOHTTP = False

try:
    import winsound
    HAVE_WINSOUND = True
except Exception:
    HAVE_WINSOUND = False


DARK_PALETTE: Dict[str, str] = {
    "name": "dark",
    "bg": "#1e1e2e",
    "card": "#2a2a3c",
    "card_alt": "#33334a",
    "text": "#cdd6f4",
    "muted": "#6c7086",
    "accent": "#89b4fa",
    "accent_dim": "#5a7bbf",
    "correct": "#a6e3a1",
    "incorrect": "#f38ba8",
    "border": "#313244",
    "shadow": "#11111b",
    "cursor_bg": "#45475a",
}

LIGHT_PALETTE: Dict[str, str] = {
    "name": "light",
    "bg": "#eff1f5",
    "card": "#ffffff",
    "card_alt": "#e6e9ef",
    "text": "#4c4f69",
    "muted": "#9ca0b0",
    "accent": "#1e66f5",
    "accent_dim": "#7da2f7",
    "correct": "#40a02b",
    "incorrect": "#d20f39",
    "border": "#dce0e8",
    "shadow": "#bcc0cc",
    "cursor_bg": "#ccd0da",
}

FALLBACK_QUOTES: List[str] = [
    "The only way to do great work is to love what you do.",
    "Innovation distinguishes between a leader and a follower.",
    "Stay hungry, stay foolish.",
    "Simplicity is the ultimate sophistication.",
    "The journey of a thousand miles begins with a single step.",
    "Programs must be written for people to read, and only incidentally for machines to execute.",
    "Premature optimization is the root of all evil.",
    "Any fool can write code that a computer can understand. Good programmers write code that humans can understand.",
    "First, solve the problem. Then, write the code.",
    "Experience is the name everyone gives to their mistakes.",
    "Code is like humor. When you have to explain it, it is bad.",
    "The best error message is the one that never shows up.",
    "Make it work, make it right, make it fast.",
    "Talk is cheap. Show me the code.",
    "Perfection is achieved not when there is nothing more to add, but when there is nothing left to take away.",
]

COMMON_WORDS: List[str] = (
    "the be to of and a in that have I it for not on with he as you do at this "
    "but his by from they we say her she or an will my one all would there their "
    "what so up out if about who get which go me when make can like time no just "
    "him know take people into year your good some could them see other than then "
    "now look only come its over think also back after use two how our work first "
    "well way even new want because any these give day most us"
).split()

PUNCTUATION_TEXTS: List[str] = [
    "On July 4, 1776, the Continental Congress adopted the Declaration of Independence, "
    "asserting that the 13 colonies were now free and independent states -- no longer "
    "part of Britain's empire. The vote was 12-0 (New York abstained).",
    "The recipe calls for 2 1/2 cups of flour, 3/4 cup sugar, 1 tsp. vanilla, and "
    "a pinch of salt. Preheat oven to 350°F; bake for 25-30 minutes. Serves 8-10 people.",
    "Email addresses follow the form user@domain.com; URLs look like "
    "https://example.com/path?query=1&sort=asc. Prices: $19.99, 50% off, or 3 for $50!",
]

MODES: List[str] = ["15s", "30s", "60s", "120s", "Passage"]
MODE_LABELS: Dict[str, str] = {
    "15s": "15 sec", "30s": "30 sec", "60s": "1 min",
    "120s": "2 min", "Passage": "Full text",
}
MODE_DURATIONS: Dict[str, Optional[int]] = {
    "15s": 15, "30s": 30, "60s": 60, "120s": 120, "Passage": None,
}
TEXT_TYPES: List[str] = ["Common Words", "Quotes", "Punctuation"]

MONO_FONTS = ("JetBrains Mono", "Cascadia Code", "Consolas", "DejaVu Sans Mono", "Courier New")
SANS_FONTS = ("Segoe UI", "Helvetica Neue", "Ubuntu", "DejaVu Sans", "Arial")

HISTORY_PATH = Path.home() / ".typing_speed_history.json"


def round_rect(canvas: tk.Canvas, x1: float, y1: float, x2: float, y2: float,
               r: float, **kw: Any) -> int:
    """Draw a rounded rectangle on a canvas using a smoothed polygon."""
    r = min(r, (x2 - x1) / 2, (y2 - y1) / 2)
    points = [
        x1 + r, y1, x2 - r, y1, x2, y1,
        x2, y1 + r, x2, y2 - r, x2, y2,
        x2 - r, y2, x1 + r, y2, x1, y2,
        x1, y2 - r, x1, y1 + r, x1, y1,
    ]
    return canvas.create_polygon(points, smooth=True, **kw)


def lerp_color(c1: str, c2: str, t: float) -> str:
    """Linearly interpolate between two hex colors."""
    t = max(0.0, min(1.0, t))
    r1, g1, b1 = int(c1[1:3], 16), int(c1[3:5], 16), int(c1[5:7], 16)
    r2, g2, b2 = int(c2[1:3], 16), int(c2[3:5], 16), int(c2[5:7], 16)
    r = int(r1 + (r2 - r1) * t)
    g = int(g1 + (g2 - g1) * t)
    b = int(b1 + (b2 - b1) * t)
    return f"#{r:02x}{g:02x}{b:02x}"


class Theme:
    """Manages the active color palette and font configuration."""

    def __init__(self) -> None:
        self.dark = DARK_PALETTE
        self.light = LIGHT_PALETTE
        self.current: Dict[str, str] = self.dark

    def toggle(self) -> str:
        """Switch between dark and light palettes. Returns the new name."""
        self.current = self.light if self.current is self.dark else self.dark
        return self.current["name"]

    def set(self, name: str) -> None:
        """Set the theme by name."""
        self.current = self.light if name == "light" else self.dark

    @property
    def is_dark(self) -> bool:
        return self.current is self.dark

    def p(self, key: str) -> str:
        """Get a palette value by key."""
        return self.current[key]


class Storage:
    """Persists personal best and recent results to a JSON file."""

    def __init__(self, path: Path = HISTORY_PATH) -> None:
        self.path = path
        self.data: Dict[str, Any] = {"best_wpm": 0, "results": [], "theme": "dark"}
        self.load()

    def load(self) -> None:
        try:
            if self.path.exists():
                with open(self.path, "r", encoding="utf-8") as f:
                    loaded = json.load(f)
                self.data.update(loaded)
        except Exception:
            pass

    def save(self) -> None:
        try:
            with open(self.path, "w", encoding="utf-8") as f:
                json.dump(self.data, f, indent=2)
        except Exception:
            pass

    def add_result(self, wpm: float, accuracy: float, errors: int,
                   mode: str, consistency: float) -> bool:
        """Record a result. Returns True if a new personal best was set."""
        is_best = wpm > self.data.get("best_wpm", 0)
        if is_best:
            self.data["best_wpm"] = wpm
        self.data["results"].insert(0, {
            "wpm": round(wpm, 1),
            "accuracy": round(accuracy, 1),
            "errors": errors,
            "mode": mode,
            "consistency": round(consistency, 1),
            "time": time.time(),
        })
        self.data["results"] = self.data["results"][:10]
        self.save()
        return is_best

    def get_theme(self) -> str:
        return self.data.get("theme", "dark")

    def set_theme(self, name: str) -> None:
        self.data["theme"] = name
        self.save()


class QuoteFetcher:
    """Fetches random quotes asynchronously with a fallback list."""

    URL = "https://api.quotable.io/random"

    def __init__(self) -> None:
        self._fallback = list(FALLBACK_QUOTES)

    async def fetch(self) -> str:
        """Return a random quote, fetching from the API or falling back."""
        if HAVE_AIOHTTP:
            try:
                timeout = aiohttp.ClientTimeout(total=3)
                async with aiohttp.ClientSession(timeout=timeout) as session:
                    async with session.get(self.URL) as resp:
                        if resp.status == 200:
                            data = await resp.json()
                            content = data.get("content", "")
                            if content:
                                return content
            except Exception:
                pass
        try:
            import urllib.request
            req = urllib.request.Request(self.URL, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=3) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                content = data.get("content", "")
                if content:
                    return content
        except Exception:
            pass
        return random.choice(self._fallback)

    def fallback(self) -> str:
        return random.choice(self._fallback)


class StatsTracker:
    """Computes live typing statistics."""

    def __init__(self) -> None:
        self.reset()

    def reset(self) -> None:
        self.start_time: Optional[float] = None
        self.correct_chars: int = 0
        self.incorrect_chars: int = 0
        self.total_typed: int = 0
        self.errors: int = 0
        self.wpm_samples: List[Tuple[float, float]] = []

    def start(self) -> None:
        if self.start_time is None:
            self.start_time = time.time()

    @property
    def elapsed(self) -> float:
        if self.start_time is None:
            return 0.0
        return time.time() - self.start_time

    def record(self, is_correct: bool) -> None:
        self.total_typed += 1
        if is_correct:
            self.correct_chars += 1
        else:
            self.incorrect_chars += 1
            self.errors += 1

    def unrecord(self) -> None:
        """Called on backspace to undo the last character's stats."""
        if self.total_typed == 0:
            return
        self.total_typed -= 1

    def sample_wpm(self) -> float:
        """Take a WPM sample for the consistency/chart calculation."""
        wpm, _, _, _ = self.compute()
        self.wpm_samples.append((self.elapsed, wpm))
        return wpm

    def compute(self) -> Tuple[float, float, float, int]:
        """Return (net_wpm, raw_wpm, accuracy, errors)."""
        e = self.elapsed
        if e <= 0:
            return 0.0, 0.0, 100.0, self.errors
        minutes = e / 60.0
        net_wpm = (self.correct_chars / 5.0) / minutes
        raw_wpm = (self.total_typed / 5.0) / minutes
        if self.total_typed > 0:
            accuracy = (self.correct_chars / self.total_typed) * 100.0
        else:
            accuracy = 100.0
        return net_wpm, raw_wpm, accuracy, self.errors

    def consistency(self) -> float:
        """Compute consistency as 100 - coefficient_of_variation of WPM samples."""
        if len(self.wpm_samples) < 2:
            return 100.0
        wpms = [w for _, w in self.wpm_samples if w > 0]
        if len(wpms) < 2:
            return 100.0
        mean = sum(wpms) / len(wpms)
        if mean == 0:
            return 100.0
        variance = sum((w - mean) ** 2 for w in wpms) / len(wpms)
        std = math.sqrt(variance)
        cv = std / mean
        return max(0.0, min(100.0, (1.0 - cv) * 100.0))


class RoundedFrame:
    """A rounded-rectangle card drawn on a canvas with a drop shadow."""

    def __init__(self, parent: tk.Canvas, x: float, y: float, w: float, h: float,
                 radius: float = 16, theme: Optional[Theme] = None,
                 fill_key: str = "card", shadow: bool = True) -> None:
        self.parent = parent
        self.x = x
        self.y = y
        self.w = w
        self.h = h
        self.radius = radius
        self.theme = theme
        self.fill_key = fill_key
        self.shadow = shadow
        self.shadow_id: Optional[int] = None
        self.body_id: Optional[int] = None
        self.draw()

    def draw(self) -> None:
        if self.body_id is not None:
            self.parent.delete(self.body_id)
        if self.shadow_id is not None:
            self.parent.delete(self.shadow_id)
        fill = self.theme.p(self.fill_key) if self.theme else "#2a2a3c"
        if self.shadow:
            sh = self.theme.p("shadow") if self.theme else "#11111b"
            self.shadow_id = round_rect(
                self.parent, self.x + 2, self.y + 4,
                self.x + self.w + 2, self.y + self.h + 4,
                self.radius, fill=sh, outline=""
            )
        self.body_id = round_rect(
            self.parent, self.x, self.y, self.x + self.w, self.y + self.h,
            self.radius, fill=fill, outline=""
        )

    def retheme(self) -> None:
        self.draw()


class RoundedButton:
    """A canvas-based rounded button with hover/press color animation."""

    def __init__(self, parent: tk.Canvas, x: float, y: float, w: float, h: float,
                 text: str, callback: Callable[[], None],
                 theme: Theme, fill_key: str = "card_alt",
                 text_key: str = "text", radius: float = 12,
                 active_fill: Optional[str] = None) -> None:
        self.parent = parent
        self.x = x
        self.y = y
        self.w = w
        self.h = h
        self.text = text
        self.callback = callback
        self.theme = theme
        self.fill_key = fill_key
        self.text_key = text_key
        self.radius = radius
        self.active_fill = active_fill
        self.enabled = True
        self.hover = False
        self.pressed = False
        self.current_t = 0.0
        self.target_t = 0.0
        self.anim_id: Optional[str] = None
        self.body_id: Optional[int] = None
        self.text_id: Optional[int] = None
        self.draw()
        self._bind()

    def _base_fill(self) -> str:
        if self.active_fill:
            return self.active_fill
        return self.theme.p(self.fill_key)

    def draw(self) -> None:
        if self.body_id is not None:
            self.parent.delete(self.body_id)
        if self.text_id is not None:
            self.parent.delete(self.text_id)
        base = self._base_fill()
        hover_color = lerp_color(base, self.theme.p("accent"), 0.25)
        press_color = lerp_color(base, self.theme.p("accent"), 0.45)
        if self.pressed:
            color = press_color
        else:
            color = lerp_color(base, hover_color, self.current_t)
        self.body_id = round_rect(
            self.parent, self.x, self.y, self.x + self.w, self.y + self.h,
            self.radius, fill=color, outline=""
        )
        cx = self.x + self.w / 2
        cy = self.y + self.h / 2
        text_color = self.theme.p(self.text_key)
        if self.current_t > 0.3 or self.pressed:
            text_color = lerp_color(self.theme.p(self.text_key), self.theme.p("accent"), 0.6)
        self.text_id = self.parent.create_text(
            cx, cy, text=self.text, fill=text_color,
            font=(SANS_FONTS[0], 12, "bold"), anchor="center"
        )
        self.parent.tag_lower(self.body_id, self.text_id)

    def _bind(self) -> None:
        self.parent.tag_bind(self.body_id, "<Enter>", self._on_enter, add="+")
        self.parent.tag_bind(self.text_id, "<Enter>", self._on_enter, add="+")
        self.parent.tag_bind(self.body_id, "<Leave>", self._on_leave, add="+")
        self.parent.tag_bind(self.text_id, "<Leave>", self._on_leave, add="+")
        self.parent.tag_bind(self.body_id, "<ButtonPress-1>", self._on_press, add="+")
        self.parent.tag_bind(self.text_id, "<ButtonPress-1>", self._on_press, add="+")
        self.parent.tag_bind(self.body_id, "<ButtonRelease-1>", self._on_release, add="+")
        self.parent.tag_bind(self.text_id, "<ButtonRelease-1>", self._on_release, add="+")

    def _on_enter(self, _e: Any) -> None:
        if not self.enabled:
            return
        self.hover = True
        self.target_t = 1.0
        self.parent.config(cursor="hand2")
        self._animate()

    def _on_leave(self, _e: Any) -> None:
        self.hover = False
        self.pressed = False
        self.target_t = 0.0
        self.parent.config(cursor="")
        self._animate()

    def _on_press(self, _e: Any) -> None:
        if not self.enabled:
            return
        self.pressed = True
        self.draw()

    def _on_release(self, _e: Any) -> None:
        self.pressed = False
        self.draw()
        if self.hover and self.enabled:
            self.callback()

    def _animate(self) -> None:
        if self.anim_id is not None:
            self.parent.after_cancel(self.anim_id)
        speed = 0.18
        diff = self.target_t - self.current_t
        if abs(diff) < 0.01:
            self.current_t = self.target_t
            self.draw()
            return
        self.current_t += diff * speed
        self.draw()
        self.anim_id = self.parent.after(16, self._animate)

    def set_active(self, active: bool) -> None:
        self.active_fill = self.theme.p("accent") if active else None
        self.draw()

    def set_text(self, text: str) -> None:
        self.text = text
        self.draw()

    def retheme(self) -> None:
        self.draw()


class AnimatedCounter:
    """Animates a number counting up to a target value on a canvas text item."""

    def __init__(self, canvas: tk.Canvas, text_id: int, target: float,
                 duration: float = 0.8, decimals: int = 0,
                 suffix: str = "") -> None:
        self.canvas = canvas
        self.text_id = text_id
        self.target = target
        self.duration = duration
        self.decimals = decimals
        self.suffix = suffix
        self.start = time.time()
        self.after_id: Optional[str] = None
        self._tick()

    def _tick(self) -> None:
        t = (time.time() - self.start) / self.duration
        if t >= 1.0:
            t = 1.0
        eased = 1 - (1 - t) ** 3
        value = self.target * eased
        if self.decimals == 0:
            text = f"{int(round(value))}{self.suffix}"
        else:
            text = f"{value:.{self.decimals}f}{self.suffix}"
        try:
            self.canvas.itemconfig(self.text_id, text=text)
        except Exception:
            return
        if t < 1.0:
            self.after_id = self.canvas.after(16, self._tick)

    def cancel(self) -> None:
        if self.after_id is not None:
            self.canvas.after_cancel(self.after_id)


class TypingEngine:
    """Core typing logic: tracks typed characters and per-character states."""

    UNTYPED = 0
    CORRECT = 1
    INCORRECT = 2

    def __init__(self) -> None:
        self.target: str = ""
        self.typed: str = ""
        self.states: List[int] = []
        self.finished: bool = False

    def set_text(self, text: str) -> None:
        self.target = text
        self.reset()

    def reset(self) -> None:
        self.typed = ""
        self.states = [self.UNTYPED] * len(self.target)
        self.finished = False

    def type_char(self, ch: str) -> Tuple[bool, bool]:
        """Type a character. Returns (changed, is_correct)."""
        if self.finished or len(self.typed) >= len(self.target):
            return False, False
        idx = len(self.typed)
        expected = self.target[idx]
        self.typed += ch
        is_correct = (ch == expected)
        self.states[idx] = self.CORRECT if is_correct else self.INCORRECT
        if len(self.typed) >= len(self.target):
            self.finished = True
        return True, is_correct

    def backspace(self) -> bool:
        """Remove the last typed character. Returns True if changed."""
        if not self.typed:
            return False
        idx = len(self.typed) - 1
        self.typed = self.typed[:-1]
        self.states[idx] = self.UNTYPED
        self.finished = False
        return True

    @property
    def cursor_pos(self) -> int:
        return len(self.typed)

    @property
    def progress(self) -> float:
        if not self.target:
            return 0.0
        return len(self.typed) / len(self.target)


class App:
    """Main application: builds the UI, wires async tasks, and runs the loop."""

    def __init__(self) -> None:
        self.root = tk.Tk()
        self.root.title("TypeSpeed")
        self.root.geometry("1000x650")
        self.root.minsize(860, 560)
        self._center_window()

        self.theme = Theme()
        self.storage = Storage()
        self.theme.set(self.storage.get_theme())
        self.fetcher = QuoteFetcher()
        self.stats = StatsTracker()
        self.engine = TypingEngine()

        self.mode: str = "30s"
        self.text_type: str = "Quotes"
        self.sound_on: bool = True
        self.focused: bool = True
        self.loading: bool = False

        self.after_ids: List[str] = []
        self.async_futures: List[Any] = []
        self.cursor_visible: bool = True
        self.idle_hint_shown: bool = False
        self.last_key_time: float = time.time()
        self.result_overlay: Optional[tk.Toplevel] = None
        self.countdown_active: bool = False
        self.past_end: bool = False

        self.loop = asyncio.new_event_loop()
        self.async_thread = threading.Thread(target=self._run_async_loop, daemon=True)
        self.async_thread.start()

        self._build_style()
        self._build_ui()
        self._apply_theme()
        self._bind_keys()
        self._new_text(silent=True)
        self._start_cursor_blink()
        self._start_idle_check()

        self.root.protocol("WM_DELETE_WINDOW", self._on_close)
        # Make sure the window actually receives keyboard focus at launch.
        self.root.after(200, self._force_focus)

    def _force_focus(self) -> None:
        try:
            self.root.lift()
            self.root.focus_force()
        except tk.TclError:
            pass

    def _run_async_loop(self) -> None:
        asyncio.set_event_loop(self.loop)
        self.loop.run_forever()

    def schedule(self, coro: Any) -> Any:
        fut = asyncio.run_coroutine_threadsafe(coro, self.loop)
        self.async_futures.append(fut)
        return fut

    def _center_window(self) -> None:
        self.root.update_idletasks()
        w = self.root.winfo_width()
        h = self.root.winfo_height()
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        x = (sw - w) // 2
        y = (sh - h) // 2
        self.root.geometry(f"+{x}+{y}")

    def _build_style(self) -> None:
        self.style = ttk.Style(self.root)
        try:
            self.style.theme_use("clam")
        except Exception:
            pass

    def _build_ui(self) -> None:
        self.root.configure(bg=self.theme.p("bg"))
        self.bg_canvas = tk.Canvas(self.root, highlightthickness=0, bd=0)
        self.bg_canvas.place(x=0, y=0, relwidth=1, relheight=1)
        self.bg_canvas.bind("<Configure>", self._on_resize)

        self.content = tk.Frame(self.root, bg=self.theme.p("bg"))
        self.content.place(x=0, y=0, relwidth=1, relheight=1)

        self._build_topbar()
        self._build_stats_row()
        self._build_guide_row()
        self._build_typing_card()
        self._build_bottombar()
        self._build_focus_hint()

    def _build_topbar(self) -> None:
        self.topbar = tk.Frame(self.content, height=56)
        self.topbar.pack(fill="x", padx=16, pady=(12, 4))
        self.topbar.pack_propagate(False)

        self.title_label = tk.Label(
            self.topbar, text="TypeSpeed", anchor="w",
            font=(SANS_FONTS[0], 14, "bold"))
        self.title_label.pack(side="left", padx=8, pady=10)

        self.subtitle_label = tk.Label(
            self.topbar, text="Test your typing speed",
            anchor="w", font=(SANS_FONTS[0], 10))
        self.subtitle_label.pack(side="left", padx=(4, 8), pady=(14, 0))

        btn_frame = tk.Frame(self.topbar)
        btn_frame.pack(side="right", padx=8)

        self.theme_btn = tk.Label(
            btn_frame, text="🌙", font=(SANS_FONTS[0], 16),
            cursor="hand2", padx=10, pady=4)
        self.theme_btn.pack(side="right", padx=4)
        self.theme_btn.bind("<Button-1>", lambda e: self._toggle_theme())

        self.sound_btn = tk.Label(
            btn_frame, text="🔊", font=(SANS_FONTS[0], 16),
            cursor="hand2", padx=10, pady=4)
        self.sound_btn.pack(side="right", padx=4)
        self.sound_btn.bind("<Button-1>", lambda e: self._toggle_sound())

    def _build_stats_row(self) -> None:
        self.stats_frame = tk.Frame(self.content)
        self.stats_frame.pack(fill="x", padx=24, pady=4)

        self.stat_cards: Dict[str, Dict[str, Any]] = {}
        labels = [
            ("wpm", "Typing Speed (WPM)"),
            ("acc", "Accuracy (%)"),
            ("err", "Errors"),
            ("time", "Time Remaining (seconds)"),
        ]
        for key, label in labels:
            card = tk.Frame(self.stats_frame)
            card.pack(side="left", expand=True, fill="both", padx=6)
            lbl = tk.Label(card, text=label, font=(SANS_FONTS[0], 11))
            lbl.pack(pady=(10, 0))
            num = tk.Label(card, text="0", font=(SANS_FONTS[0], 28, "bold"))
            num.pack(pady=(3, 8))
            self.stat_cards[key] = {"frame": card, "num": num, "label": lbl}

    def _build_guide_row(self) -> None:
        self.guide_frame = tk.Frame(self.content)
        self.guide_frame.pack(fill="x", padx=30, pady=(2, 0))

        self.instruction_label = tk.Label(
            self.guide_frame,
            text="Type the displayed text to start the test.",
            font=(SANS_FONTS[0], 10))
        self.instruction_label.pack(side="left")

        self.legend_frame = tk.Frame(self.guide_frame)
        self.legend_frame.pack(side="right")
        self.legend_labels: List[tk.Label] = []
        for label, color_key in (
            ("● Correct", "correct"),
            ("● Incorrect", "incorrect"),
            ("● Remaining", "muted"),
        ):
            legend_label = tk.Label(
                self.legend_frame, text=label,
                font=(SANS_FONTS[0], 9))
            legend_label.pack(side="left", padx=(8, 0))
            self.legend_labels.append(legend_label)
            legend_label.configure(fg=self.theme.p(color_key))

    def _build_typing_card(self) -> None:
        self.typing_frame = tk.Frame(self.content)
        self.typing_frame.pack(fill="both", expand=True, padx=24, pady=8)

        self.typing_canvas = tk.Canvas(
            self.typing_frame, highlightthickness=0, bd=0)
        self.typing_canvas.pack(fill="both", expand=True)
        self.typing_canvas.bind("<Configure>", self._on_typing_resize)

        self.text_widget = tk.Text(
            self.typing_canvas, wrap="word", bd=0, highlightthickness=0,
            padx=36, pady=30, spacing1=6, spacing3=6,
            font=(MONO_FONTS[0], 22), insertwidth=0, cursor="",
            selectbackground=self.theme.p("accent"),
            selectforeground=self.theme.p("card"),
            exportselection=False,
            state="disabled", undo=False)
        self.text_window_id: Optional[int] = None


        self.text_widget.bind("<<Paste>>", lambda e: "break")
        self.text_widget.bind("<Control-v>", lambda e: "break")
        self.text_widget.bind("<Control-V>", lambda e: "break")

        self.glow_id: Optional[int] = None

    def _on_typing_resize(self, _e: Any) -> None:
        self._place_text_widget()
        self._draw_glow()

    def _place_text_widget(self) -> None:
        cw = self.typing_canvas.winfo_width()
        ch = self.typing_canvas.winfo_height()
        if cw <= 1 or ch <= 1:
            return
        margin = 8
        if self.text_window_id is None:
            self.text_window_id = self.typing_canvas.create_window(
                cw / 2, ch / 2, window=self.text_widget,
                width=cw - margin * 2, height=ch - margin * 2)
        else:
            self.typing_canvas.coords(
                self.text_window_id, cw / 2, ch / 2)
            self.typing_canvas.itemconfig(
                self.text_window_id, width=cw - margin * 2, height=ch - margin * 2)
        self._draw_card_bg()

    def _draw_card_bg(self) -> None:
        cw = self.typing_canvas.winfo_width()
        ch = self.typing_canvas.winfo_height()
        if cw <= 1:
            return
        if hasattr(self, "_card_shadow_id") and self._card_shadow_id is not None:
            self.typing_canvas.delete(self._card_shadow_id)
        if hasattr(self, "_card_id") and self._card_id is not None:
            self.typing_canvas.delete(self._card_id)
        self._card_shadow_id = round_rect(
            self.typing_canvas, 4, 6, cw - 4, ch - 4, 18,
            fill=self.theme.p("shadow"), outline="")
        self._card_id = round_rect(
            self.typing_canvas, 2, 2, cw - 6, ch - 8, 18,
            fill=self.theme.p("card"), outline="")
        self.typing_canvas.tag_lower(self._card_shadow_id, self._card_id)
        if self.text_window_id is not None:
            self.typing_canvas.tag_lower(self._card_id, self.text_window_id)
        self._draw_glow()

    def _draw_glow(self) -> None:
        cw = self.typing_canvas.winfo_width()
        ch = self.typing_canvas.winfo_height()
        if cw <= 1:
            return
        if self.glow_id is not None:
            self.typing_canvas.delete(self.glow_id)
        color = self.theme.p("accent") if self.focused else self.theme.p("border")
        self.glow_id = round_rect(
            self.typing_canvas, 0, 0, cw - 2, ch - 6, 20,
            fill="", outline=color, width=2)

    def _build_bottombar(self) -> None:
        self.bottombar = tk.Frame(self.content, height=64)
        self.bottombar.pack(fill="x", padx=24, pady=(4, 12))
        self.bottombar.pack_propagate(False)

        self.mode_frame = tk.Frame(self.bottombar)
        self.mode_frame.pack(side="left", padx=4, pady=10)
        self.mode_buttons: Dict[str, tk.Label] = {}
        for m in MODES:
            b = tk.Label(self.mode_frame, text=MODE_LABELS[m], padx=14, pady=6,
                         font=(SANS_FONTS[0], 11, "bold"), cursor="hand2")
            b.pack(side="left", padx=3)
            b.bind("<Button-1>", lambda e, mode=m: self._set_mode(mode))
            self.mode_buttons[m] = b

        self.type_frame = tk.Frame(self.bottombar)
        self.type_frame.pack(side="left", padx=(16, 4), pady=10)
        self.type_buttons: Dict[str, tk.Label] = {}
        for t in TEXT_TYPES:
            b = tk.Label(self.type_frame, text=t, padx=12, pady=6,
                         font=(SANS_FONTS[0], 10), cursor="hand2")
            b.pack(side="left", padx=2)
            b.bind("<Button-1>", lambda e, tt=t: self._set_text_type(tt))
            self.type_buttons[t] = b

        self.restart_btn = tk.Label(
            self.bottombar, text="↻ Restart", padx=16, pady=8,
            font=(SANS_FONTS[0], 12, "bold"), cursor="hand2")
        self.restart_btn.pack(side="right", padx=8, pady=10)
        self.restart_btn.bind("<Button-1>", lambda e: self._restart())
        self.restart_btn.bind("<Enter>", lambda e: self._hover_label(
            self.restart_btn, self.theme.p("accent")))
        self.restart_btn.bind("<Leave>", lambda e: self._hover_label(
            self.restart_btn, self.theme.p("card_alt")))

    def _hover_label(self, label: tk.Label, color: str) -> None:
        label.configure(bg=color)

    def _build_focus_hint(self) -> None:
        self.focus_hint = tk.Label(
            self.root, text="Click here or start typing",
            font=(SANS_FONTS[0], 13), cursor="hand2")
        self.focus_hint.bind("<Button-1>", lambda e: self._focus_text())
        self.root.bind("<FocusIn>", self._on_focus_in)
        self.root.bind("<FocusOut>", self._on_focus_out)

    def _on_focus_in(self, _e: Any) -> None:
        self.focused = True
        self._draw_glow()
        self._hide_focus_hint()

    def _on_focus_out(self, _e: Any) -> None:
        self.focused = False
        self._draw_glow()
        self._show_focus_hint()

    def _show_focus_hint(self) -> None:
        if self.engine.finished or self.loading:
            return
        self.focus_hint.place(relx=0.5, rely=0.5, anchor="center")

    def _hide_focus_hint(self) -> None:
        self.focus_hint.place_forget()

    def _focus_text(self) -> None:
        """Keep the application ready to receive keyboard input."""
        try:
            self.root.focus_force()
        except tk.TclError:
            pass
        self.focused = True
        self._hide_focus_hint()
        self._draw_glow()
    def _bind_keys(self) -> None:
        """Bind keyboard events globally so input works across child widgets."""
        # Global keyboard bindings
        self.root.bind_all("<KeyPress>", self._on_key, add="+")
        # Global shortcuts
        self.root.bind_all(
            "<Escape>",
            lambda event: self._restart(),
            add="+"
            )
        self.root.bind_all(
            "<Tab>",
            self._on_tab,
            add="+"
        )
        # Clicking the typing area re-grabs focus (was defined but never bound)
        self.root.bind_all("<Button-1>", self._on_click, add="+")

    def _on_click(self, event: Any) -> None:
        """Restore typing readiness when the user clicks the typing area."""
        widget = event.widget
        if widget in (
            self.typing_canvas,
            self.text_widget,
            self.content,
            self.typing_frame,
            ):
            self._focus_text()
    def _on_tab(self, _e: Any) -> None:
        idx = MODES.index(self.mode)
        self._set_mode(MODES[(idx + 1) % len(MODES)])
        return "break"

    def _on_resize(self, _e: Any) -> None:
        self.bg_canvas.config(width=self.root.winfo_width(),
                              height=self.root.winfo_height())

    def _is_modifier(self, keysym: str) -> bool:
        modifiers = {"Shift_L", "Shift_R", "Control_L", "Control_R",
                     "Alt_L", "Alt_R", "Meta_L", "Meta_R", "Super_L",
                     "Super_R", "Caps_Lock", "Num_Lock", "Insert",
                     "Home", "End", "Prior", "Next", "Up", "Down",
                     "Left", "Right", "F1", "F2", "F3", "F4", "F5",
                     "F6", "F7", "F8", "F9", "F10", "F11", "F12",
                     "Print", "Scroll_Lock", "Pause", "Menu"}
        return keysym in modifiers

    def _on_key(self, event: Any) -> Optional[str]:
        keysym = event.keysym
        if keysym == "Escape":
            return
        if keysym == "Tab":
            return "break"
        if self._is_modifier(keysym):
            return
        # On Windows, Tk sets bit 0x8 when NumLock is ON (not Alt), and AltGr
        # arrives as Control+Alt. Use the correct Alt bit per platform.
        is_windows = sys.platform.startswith("win")
        alt_mask = 0x20000 if is_windows else 0x8
        ctrl = bool(event.state & 0x4)
        alt = bool(event.state & alt_mask)
        if ctrl and not alt:
            if keysym in ("v", "V"):
                return "break"
            return
        if alt and not ctrl:
            return
        if self.loading:
            return
        if keysym == "BackSpace":
            if self.engine.finished:
                return
            if not self.focused:
                self._focus_text()
            self.last_key_time = time.time()
            self.idle_hint_shown = False
            self._hide_idle_hint()
            if self.engine.backspace():
                self.stats.unrecord()
                self._update_tags_from(len(self.engine.typed))
                self._move_cursor()
            return
        if keysym == "Return":
            if self.engine.finished:
                self._new_text()
                return
            ch = "\n"
        else:
            if self.engine.finished:
                return
            ch = event.char
            if ch == "" or len(ch) != 1:
                return
            if ord(ch) < 32 and ch != "\n":
                return
        if not self.focused:
            self._focus_text()
        self.last_key_time = time.time()
        self.idle_hint_shown = False
        self._hide_idle_hint()

        if self.stats.start_time is None:
            self.stats.start()
            self._start_timer()

        changed, is_correct = self.engine.type_char(ch)
        if not changed:
            self.past_end = True
            return
        self.stats.record(is_correct)
        self._update_tags_from(len(self.engine.typed) - 1)
        self._move_cursor()
        self._play_key_sound(is_correct)
        self._auto_scroll()

        if self.engine.finished:
            self._finish()
        return None

    def _load_text_into_widget(self) -> None:
        self.text_widget.config(state="normal")
        self.text_widget.delete("1.0", "end")
        self.text_widget.insert("1.0", self.engine.target)
        self.text_widget.config(state="disabled")
        self._init_tags()

    def _init_tags(self) -> None:
        self.text_widget.tag_configure("muted", foreground=self.theme.p("muted"))
        self.text_widget.tag_configure("correct", foreground=self.theme.p("correct"))
        self.text_widget.tag_configure("incorrect", foreground=self.theme.p("incorrect"))
        self.text_widget.tag_configure("incorrect_space",
                                        foreground=self.theme.p("incorrect"),
                                        background=self.theme.p("incorrect"))
        self.text_widget.tag_configure("cursor",
                                        foreground=self.theme.p("text"),
                                        underline=True)
        n = len(self.engine.target)
        if n > 0:
            self.text_widget.tag_add("muted", "1.0", f"1.{n}")
            self._move_cursor()

    def _update_tags_from(self, idx: int) -> None:
        if idx < 0 or idx >= len(self.engine.states):
            return
        self.text_widget.tag_remove("muted", f"1.{idx}", f"1.{idx+1}")
        self.text_widget.tag_remove("correct", f"1.{idx}", f"1.{idx+1}")
        self.text_widget.tag_remove("incorrect", f"1.{idx}", f"1.{idx+1}")
        self.text_widget.tag_remove("incorrect_space", f"1.{idx}", f"1.{idx+1}")
        state = self.engine.states[idx]
        if state == TypingEngine.CORRECT:
            self.text_widget.tag_add("correct", f"1.{idx}", f"1.{idx+1}")
        elif state == TypingEngine.INCORRECT:
            if self.engine.target[idx] == " ":
                self.text_widget.tag_add("incorrect_space", f"1.{idx}", f"1.{idx+1}")
            else:
                self.text_widget.tag_add("incorrect", f"1.{idx}", f"1.{idx+1}")
        else:
            self.text_widget.tag_add("muted", f"1.{idx}", f"1.{idx+1}")

    def _move_cursor(self) -> None:
        self.text_widget.tag_remove("cursor", "1.0", "end")
        pos = self.engine.cursor_pos
        if pos < len(self.engine.target) and self.cursor_visible:
            self.text_widget.tag_add("cursor", f"1.{pos}", f"1.{pos+1}")

    def _start_cursor_blink(self) -> None:
        def blink() -> None:
            self.cursor_visible = not self.cursor_visible
            self._move_cursor()
            aid = self.root.after(500, blink)
            self.after_ids.append(aid)
        blink()

    def _start_idle_check(self) -> None:
        def check() -> None:
            if (not self.engine.finished and not self.loading
                    and self.stats.start_time is None
                    and time.time() - self.last_key_time > 5
                    and not self.idle_hint_shown):
                self._show_idle_hint()
                self.idle_hint_shown = True
            elif self.idle_hint_shown and time.time() - self.last_key_time <= 5:
                self._hide_idle_hint()
                self.idle_hint_shown = False
            aid = self.root.after(1000, check)
            self.after_ids.append(aid)
        check()

    def _show_idle_hint(self) -> None:
        if not hasattr(self, "idle_label"):
            self.idle_label = tk.Label(
                self.root, text="⌨  Start typing to begin the test...",
                font=(SANS_FONTS[0], 12), cursor="hand2")
            self.idle_label.bind("<Button-1>", lambda e: self._focus_text())
        self.idle_label.configure(bg=self.theme.p("accent"), fg=self.theme.p("card"))
        self.idle_label.place(relx=0.5, rely=0.58, anchor="center")

    def _hide_idle_hint(self) -> None:
        if hasattr(self, "idle_label"):
            self.idle_label.place_forget()

    def _start_timer(self) -> None:
        duration = MODE_DURATIONS[self.mode]
        if duration is None:
            self.countdown_active = False
            return
        self.countdown_active = True
        self._start_stats_ticker()
        self._start_countdown(duration)

    def _start_stats_ticker(self) -> None:
        if hasattr(self, "_ticker_id") and self._ticker_id is not None:
            return
        def tick() -> None:
            if not self.engine.finished:
                self._update_live_stats()
                self.stats.sample_wpm()
            self._ticker_id = self.root.after(100, tick)
            self.after_ids.append(self._ticker_id)
        self._ticker_id = self.root.after(100, tick)
        self.after_ids.append(self._ticker_id)

    def _start_countdown(self, duration: int) -> None:
        def tick() -> None:
            if self.engine.finished:
                return
            elapsed = self.stats.elapsed
            remaining = duration - elapsed
            if remaining <= 0:
                self._finish()
                return
            self._update_progress_bar(elapsed / duration)
            aid = self.root.after(100, tick)
            self.after_ids.append(aid)
        tick()

    def _update_live_stats(self) -> None:
        net, raw, acc, err = self.stats.compute()
        duration = MODE_DURATIONS[self.mode]
        if duration is not None:
            time_text = f"{max(0, duration - self.stats.elapsed):.0f}s"
        else:
            time_text = f"{self.stats.elapsed:.0f}s"
        self.stat_cards["wpm"]["num"].configure(text=f"{net:.0f}")
        self.stat_cards["acc"]["num"].configure(text=f"{acc:.0f}%")
        self.stat_cards["err"]["num"].configure(text=f"{err}")
        self.stat_cards["time"]["num"].configure(text=time_text)

    def _update_progress_bar(self, frac: float) -> None:
        if not hasattr(self, "progress_canvas"):
            return
        frac = max(0.0, min(1.0, frac))
        self.progress_frac = frac
        self._draw_progress()

    def _draw_progress(self) -> None:
        if not hasattr(self, "progress_canvas"):
            return
        self.progress_canvas.delete("all")
        w = self.progress_canvas.winfo_width()
        h = self.progress_canvas.winfo_height()
        if w <= 1:
            return
        round_rect(self.progress_canvas, 0, 0, w, h, h / 2,
                   fill=self.theme.p("card_alt"), outline="")
        frac = getattr(self, "progress_frac", 0.0)
        duration = MODE_DURATIONS[self.mode]
        if duration is not None:
            remaining = duration - self.stats.elapsed
            if remaining <= 5:
                color = lerp_color(self.theme.p("accent"),
                                   self.theme.p("incorrect"),
                                   1.0 - remaining / 5.0)
            else:
                color = self.theme.p("accent")
        else:
            color = self.theme.p("accent")
        fw = max(h, w * frac)
        if fw > h:
            round_rect(self.progress_canvas, 0, 0, fw, h, h / 2,
                       fill=color, outline="")

    def _auto_scroll(self) -> None:
        pos = self.engine.cursor_pos
        if pos <= 0:
            return
        try:
            bbox = self.text_widget.bbox(f"1.{pos}")
            if bbox is None:
                self.text_widget.see(f"1.{pos}")
                return
            y = bbox[1]
            ch = self.text_widget.winfo_height()
            if y < 30 or y > ch - 60:
                self.text_widget.see(f"1.{pos}")
        except Exception:
            pass

    def _play_key_sound(self, is_correct: bool) -> None:
        if not self.sound_on:
            return
        try:
            if HAVE_WINSOUND:
                if is_correct:
                    winsound.Beep(800, 12)
                else:
                    winsound.Beep(300, 20)
            else:
                self.root.bell()
        except Exception:
            pass

    def _set_mode(self, mode: str) -> None:
        if mode == self.mode:
            return
        self.mode = mode
        self._style_mode_buttons()
        self._restart()

    def _set_text_type(self, text_type: str) -> None:
        if text_type == self.text_type:
            return
        self.text_type = text_type
        self._style_type_buttons()
        self._new_text()

    def _style_mode_buttons(self) -> None:
        for m, b in self.mode_buttons.items():
            if m == self.mode:
                b.configure(bg=self.theme.p("accent"), fg=self.theme.p("card"))
            else:
                b.configure(bg=self.theme.p("card_alt"), fg=self.theme.p("muted"))

    def _style_type_buttons(self) -> None:
        for t, b in self.type_buttons.items():
            if t == self.text_type:
                b.configure(bg=self.theme.p("accent_dim"), fg=self.theme.p("card"))
            else:
                b.configure(bg=self.theme.p("card_alt"), fg=self.theme.p("muted"))

    def _generate_text(self) -> str:
        if self.text_type == "Common Words":
            count = random.randint(45, 70)
            return " ".join(random.choices(COMMON_WORDS, k=count))
        if self.text_type == "Punctuation":
            return random.choice(PUNCTUATION_TEXTS)

        return random.choice(FALLBACK_QUOTES)

    def _new_text(self, silent: bool = False) -> None:
        self._cancel_tasks()
        self.engine.finished = False
        self.loading = False
        self.stats.reset()
        self._reset_stat_display()

        if self.text_type == "Quotes" and not silent:
            self._show_loading_shimmer()
            self.loading = True
            self.schedule(self._fetch_and_set_quote())
        else:
            text = self._generate_text()
            self.engine.set_text(text)
            self._load_text_into_widget()
        self._focus_text()

    async def _fetch_and_set_quote(self) -> None:
        try:
            quote = await self.fetcher.fetch()
        except Exception:
            quote = self.fetcher.fallback()
        self.root.after(0, self._on_quote_loaded, quote)

    def _on_quote_loaded(self, quote: str) -> None:
        self.loading = False
        self._hide_loading_shimmer()
        self.engine.set_text(quote)
        self._load_text_into_widget()
        self._focus_text()

    def _show_loading_shimmer(self) -> None:
        self.text_widget.config(state="normal")
        self.text_widget.delete("1.0", "end")
        self.text_widget.insert("1.0", "Loading quote...")
        self.text_widget.config(state="disabled")
        self.text_widget.tag_configure("shimmer",
                                        foreground=self.theme.p("accent"))
        self.text_widget.tag_add("shimmer", "1.0", "end")
        self._shimmer_on = True
        self._shimmer_step()

    def _shimmer_step(self) -> None:
        if not self.loading:
            return
        self._shimmer_on = not getattr(self, "_shimmer_on", True)
        color = self.theme.p("accent") if self._shimmer_on else self.theme.p("muted")
        self.text_widget.tag_configure("shimmer", foreground=color)
        aid = self.root.after(400, self._shimmer_step)
        self.after_ids.append(aid)

    def _hide_loading_shimmer(self) -> None:
        pass

    def _reset_stat_display(self) -> None:
        self.stat_cards["wpm"]["num"].configure(text="0")
        self.stat_cards["acc"]["num"].configure(text="100%")
        self.stat_cards["err"]["num"].configure(text="0")
        duration = MODE_DURATIONS[self.mode]
        if duration is not None:
            self.stat_cards["time"]["num"].configure(text=f"{duration}s")
        else:
            self.stat_cards["time"]["num"].configure(text="0s")

    def _restart(self) -> None:
        if self.result_overlay is not None:
            self._close_result_overlay()
        self._new_text()

    def _cancel_tasks(self) -> None:
        for aid in self.after_ids:
            try:
                self.root.after_cancel(aid)
            except Exception:
                pass
        self.after_ids.clear()
        if hasattr(self, "_ticker_id") and self._ticker_id is not None:
            try:
                self.root.after_cancel(self._ticker_id)
            except Exception:
                pass
            self._ticker_id = None
        for fut in self.async_futures:
            try:
                fut.cancel()
            except Exception:
                pass
        self.async_futures.clear()
        self._start_cursor_blink()
        self._start_idle_check()

    def _finish(self) -> None:
        self.countdown_active = False
        if hasattr(self, "_ticker_id") and self._ticker_id is not None:
            try:
                self.root.after_cancel(self._ticker_id)
            except Exception:
                pass
            self._ticker_id = None
        net, raw, acc, err = self.stats.compute()
        consistency = self.stats.consistency()
        is_best = self.storage.add_result(net, acc, err, self.mode, consistency)
        self._update_live_stats()
        self._show_results(net, raw, acc, err, consistency, is_best)

    def _show_results(self, net: float, raw: float, acc: float, err: int,
                      consistency: float, is_best: bool) -> None:
        overlay = tk.Toplevel(self.root)
        overlay.overrideredirect(True)
        overlay.attributes("-alpha", 0.0)
        self.result_overlay = overlay

        rw, rh = 560, 460
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        overlay.geometry(f"{rw}x{rh}+{(sw - rw) // 2}+{(sh - rh) // 2}")
        overlay.configure(bg=self.theme.p("bg"))

        canvas = tk.Canvas(overlay, highlightthickness=0, bd=0,
                           bg=self.theme.p("bg"))
        canvas.pack(fill="both", expand=True)

        round_rect(canvas, 8, 10, rw - 8, rh - 8, 20,
                   fill=self.theme.p("shadow"), outline="")
        round_rect(canvas, 4, 4, rw - 12, rh - 12, 20,
                   fill=self.theme.p("card"), outline="")

        canvas.create_text(rw / 2, 40, text="Test Complete",
                           fill=self.theme.p("muted"),
                           font=(SANS_FONTS[0], 13, "bold"))

        wpm_id = canvas.create_text(rw / 2, 100, text="0",
                                    fill=self.theme.p("accent"),
                                    font=(SANS_FONTS[0], 56, "bold"))
        canvas.create_text(rw / 2, 140, text="Typing Speed (WPM)",
                           fill=self.theme.p("muted"),
                           font=(SANS_FONTS[0], 13))

        AnimatedCounter(canvas, wpm_id, net, duration=0.8)

        y0 = 175
        stats = [
            ("Accuracy (%)", f"{acc:.1f}%"),
            ("Consistency (%)", f"{consistency:.1f}%"),
            ("Errors", f"{err}"),
            ("Raw Speed (WPM)", f"{raw:.0f}"),
        ]
        col_w = rw / 2
        for i, (label, value) in enumerate(stats):
            col = i % 2
            row = i // 2
            cx = col_w * (col + 0.5)
            cy = y0 + row * 56
            canvas.create_text(cx, cy, text=value,
                               fill=self.theme.p("text"),
                               font=(SANS_FONTS[0], 20, "bold"))
            canvas.create_text(cx, cy + 24, text=label,
                               fill=self.theme.p("muted"),
                               font=(SANS_FONTS[0], 10))

        if is_best:
            canvas.create_text(rw / 2, 300, text="★ New Personal Best!",
                               fill=self.theme.p("correct"),
                               font=(SANS_FONTS[0], 14, "bold"))

        self._draw_chart(canvas, 40, 320, rw - 80, 90)

        btn_y = rh - 40
        restart_box = (rw / 2 - 140, btn_y - 18, rw / 2 - 10, btn_y + 18)
        new_box = (rw / 2 + 10, btn_y - 18, rw / 2 + 140, btn_y + 18)
        restart_id = round_rect(canvas, *restart_box, 10,
                                fill=self.theme.p("accent"), outline="")
        restart_text_id = canvas.create_text(
            (restart_box[0] + restart_box[2]) / 2, btn_y, text="Try Again",
            fill=self.theme.p("card"), font=(SANS_FONTS[0], 12, "bold"))
        new_id = round_rect(canvas, *new_box, 10,
                            fill=self.theme.p("card_alt"), outline="")
        new_text_id = canvas.create_text(
            (new_box[0] + new_box[2]) / 2, btn_y, text="New Text",
            fill=self.theme.p("text"), font=(SANS_FONTS[0], 12, "bold"))

        def in_box(x: float, y: float, box: Tuple[float, float, float, float]) -> bool:
            return box[0] <= x <= box[2] and box[1] <= y <= box[3]

        def on_click(e: Any) -> None:
            if in_box(e.x, e.y, restart_box):
                self._result_action("restart")
            elif in_box(e.x, e.y, new_box):
                self._result_action("new")

        def on_move(e: Any) -> None:
            if in_box(e.x, e.y, restart_box) or in_box(e.x, e.y, new_box):
                canvas.config(cursor="hand2")
            else:
                canvas.config(cursor="")

        canvas.bind("<Button-1>", on_click)
        canvas.bind("<Motion>", on_move)

        overlay.bind("<Escape>", lambda e: self._result_action("restart"))
        canvas.focus_set()
        self._fade_in(overlay, 0.0)

    def _result_action(self, action: str) -> None:
        self._close_result_overlay()
        if action == "restart":
            self._restart()
        else:
            self._new_text()

    def _close_result_overlay(self) -> None:
        if self.result_overlay is not None:
            try:
                self.result_overlay.destroy()
            except Exception:
                pass
            self.result_overlay = None

    def _fade_in(self, win: tk.Toplevel, alpha: float) -> None:
        alpha += 0.08
        if alpha >= 1.0:
            win.attributes("-alpha", 1.0)
            return
        win.attributes("-alpha", alpha)
        aid = self.root.after(16, self._fade_in, win, alpha)
        self.after_ids.append(aid)

    def _draw_chart(self, canvas: tk.Canvas, x: float, y: float,
                    w: float, h: float) -> None:
        samples = self.stats.wpm_samples
        canvas.create_text(x, y - 8, text="WPM over time", anchor="w",
                           fill=self.theme.p("muted"),
                           font=(SANS_FONTS[0], 10))
        if len(samples) < 2:
            canvas.create_text(x + w / 2, y + h / 2,
                               text="Not enough data",
                               fill=self.theme.p("muted"),
                               font=(SANS_FONTS[0], 11))
            return
        max_wpm = max(w for _, w in samples) or 1.0
        max_t = samples[-1][0] or 1.0
        for i in range(1, 5):
            gy = y + h * i / 5
            canvas.create_line(x, gy, x + w, gy,
                               fill=self.theme.p("border"), dash=(2, 3))
        pts: List[Tuple[float, float]] = []
        for t, wpm in samples:
            px = x + (t / max_t) * w
            py = y + h - (wpm / max_wpm) * h
            pts.append((px, py))
        for i in range(len(pts) - 1):
            t_frac = i / len(pts)
            color = lerp_color(self.theme.p("accent"),
                               self.theme.p("accent_dim"), t_frac)
            canvas.create_line(pts[i][0], pts[i][1],
                               pts[i + 1][0], pts[i + 1][1],
                               fill=color, width=2, smooth=True)
        fill_pts = [(x, y + h)] + pts + [(pts[-1][0], y + h)]
        canvas.create_polygon(fill_pts, fill=self.theme.p("accent"),
                              outline="", stipple="gray50")
        canvas.create_text(x, y + h + 12, text="0s", anchor="w",
                           fill=self.theme.p("muted"),
                           font=(SANS_FONTS[0], 9))
        canvas.create_text(x + w, y + h + 12, text=f"{max_t:.0f}s", anchor="e",
                           fill=self.theme.p("muted"),
                           font=(SANS_FONTS[0], 9))

    def _toggle_theme(self) -> None:
        name = self.theme.toggle()
        self.storage.set_theme(name)
        self.theme_btn.configure(text="☀️" if self.theme.is_dark else "🌙")
        self._apply_theme()

    def _toggle_sound(self) -> None:
        self.sound_on = not self.sound_on
        self.sound_btn.configure(text="🔊" if self.sound_on else "🔇")

    def _apply_theme(self) -> None:
        bg = self.theme.p("bg")
        card = self.theme.p("card")
        card_alt = self.theme.p("card_alt")
        text_c = self.theme.p("text")
        muted = self.theme.p("muted")

        self.root.configure(bg=bg)
        self.bg_canvas.configure(bg=bg)
        self.content.configure(bg=bg)

        self.topbar.configure(bg=bg)
        self.title_label.configure(bg=bg, fg=text_c)
        self.subtitle_label.configure(bg=bg, fg=muted)
        self.theme_btn.configure(bg=bg, fg=text_c,
                                 text="☀️" if self.theme.is_dark else "🌙")
        self.sound_btn.configure(bg=bg, fg=text_c)

        self.stats_frame.configure(bg=bg)
        metric_label_fg = "#000000" if not self.theme.is_dark else text_c
        for key in self.stat_cards:
            sc = self.stat_cards[key]
            sc["frame"].configure(bg=card)
            sc["num"].configure(bg=card, fg=text_c)
            sc["label"].configure(bg=card, fg=metric_label_fg)

        self.guide_frame.configure(bg=bg)
        self.instruction_label.configure(bg=bg, fg=muted)
        self.legend_frame.configure(bg=bg)
        for legend_label, color_key in zip(
                self.legend_labels, ("correct", "incorrect", "muted")):
            legend_label.configure(
                bg=bg, fg=self.theme.p(color_key))

        self.typing_frame.configure(bg=bg)
        self.typing_canvas.configure(bg=bg)
        self.text_widget.configure(bg=card, fg=muted,
                                    font=(MONO_FONTS[0], 22),
                                    insertbackground=card)
        self._draw_card_bg()

        self.bottombar.configure(bg=bg)
        self.mode_frame.configure(bg=bg)
        self.type_frame.configure(bg=bg)
        self._style_mode_buttons()
        self._style_type_buttons()
        self.restart_btn.configure(bg=card_alt, fg=text_c)

        self.focus_hint.configure(bg=card, fg=muted)
        if hasattr(self, "idle_label"):
            self.idle_label.configure(bg=self.theme.p("accent"), fg=card)

        self.text_widget.tag_configure("muted", foreground=muted)
        self.text_widget.tag_configure("correct", foreground=self.theme.p("correct"))
        self.text_widget.tag_configure("incorrect", foreground=self.theme.p("incorrect"))
        self.text_widget.tag_configure("incorrect_space",
                                        foreground=self.theme.p("incorrect"),
                                        background=self.theme.p("incorrect"))
        self.text_widget.tag_configure("cursor", foreground=text_c, underline=True)

        self.style.configure("TFrame", background=bg)
        self.style.configure("TLabel", background=bg, foreground=text_c)

        self.theme_btn.configure(text="☀️" if self.theme.is_dark else "🌙")

    def _on_close(self) -> None:
        try:
            for fut in self.async_futures:
                fut.cancel()
            self.loop.call_soon_threadsafe(self.loop.stop)
        except Exception:
            pass
        for aid in self.after_ids:
            try:
                self.root.after_cancel(aid)
            except Exception:
                pass
        self.root.destroy()

    def run(self) -> None:
        self.root.mainloop()


if __name__ == "__main__":
    App().run()
