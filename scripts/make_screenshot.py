"""
Render the widget with demo data and save docs/screenshot.png (full and compact
side by side). Nobody's real account ends up in the README this way.

    python scripts/make_screenshot.py
"""

from pathlib import Path
import sys
import time
import tkinter as tk

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from codex_usage import widget  # noqa: E402
from codex_usage.i18n import set_language  # noqa: E402

try:
    from PIL import Image, ImageGrab
except ImportError:
    sys.exit("This script needs Pillow: pip install pillow")

NOW = int(time.time())
ACCOUNT = {"type": "chatgpt", "email": "you@example.com", "planType": "plus"}
LIMITS = {"rateLimits": {
    "limitId": "codex",
    "primary": {"usedPercent": 38, "windowDurationMins": 300, "resetsAt": NOW + 2 * 3600},
    "secondary": {"usedPercent": 21, "windowDurationMins": 10080, "resetsAt": NOW + 4 * 86400},
}}
TOKENS = {"total_token_usage": {"input_tokens": 1_188_745, "output_tokens": 7_580},
          "last_token_usage": {"total_tokens": 140_749}, "model_context_window": 400_000}
OUTPUT = Path(__file__).resolve().parents[1] / "docs" / "screenshot.png"

widget.read_account = lambda: (ACCOUNT, LIMITS)
widget.recent_tokens = lambda: TOKENS
widget.save_state = lambda state: None
widget.load_state = lambda: {"x": 60, "y": 60}


def grab(root):
    root.update()
    time.sleep(0.4)
    root.update()
    x, y = root.winfo_rootx(), root.winfo_rooty()
    return ImageGrab.grab((x - 1, y - 1, x + root.winfo_width() + 1,
                           y + root.winfo_height() + 1), all_screens=True)


def main():
    set_language(sys.argv[1] if len(sys.argv) > 1 else "en")
    try:
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except (AttributeError, OSError):
        pass
    root = tk.Tk()
    app = widget.Widget(root)
    shots = []

    def step(stage=0):
        if app.data is None:
            root.after(200, step, stage)
            return
        if stage == 0:
            root.after(2500, step, 1)  # let the horizon pulse settle
        elif stage == 1:
            shots.append(grab(root))
            app.toggle_compact()
            root.after(800, step, 2)
        else:
            shots.append(grab(root))
            app.close()

    root.after(300, step)
    root.mainloop()
    gap = 24
    width = sum(shot.width for shot in shots) + gap * (len(shots) + 1)
    height = max(shot.height for shot in shots) + gap * 2
    canvas = Image.new("RGB", (width, height), "#1e1f24")
    x = gap
    for shot in shots:
        canvas.paste(shot, (x, gap))
        x += shot.width + gap
    OUTPUT.parent.mkdir(exist_ok=True)
    canvas.save(OUTPUT)
    print(OUTPUT)


if __name__ == "__main__":
    main()
