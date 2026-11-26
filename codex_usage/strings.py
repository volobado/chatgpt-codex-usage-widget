"""Interface strings, kept in one place."""

from __future__ import annotations

STRINGS = {
    "show": "Show", "pin": "Always on top", "refresh": "Refresh", "quit": "Quit",
    "hide": "Hide to tray", "compact": "Compact / full", "close": "Close",
    "loading": "Loading…", "updating": "Updating…", "updated": "Updated {time}",
    "no_windows": "Codex returned no limit windows",
    "last_session": "Last Codex session",
    "tokens": "In {input:,}  ·  Out {output:,}",
    "context": "Context ≈ {share:.0%}  ·  {used:,} / {size:,}",
    "tray_left": "Codex · {share:.0%} left", "tray_error": "Codex · update failed",
    "hours": "{n:g} h", "days": "{n:g} d", "minutes": "{n:g} min", "limit": "limit",
    "no_cli": "Codex CLI not found in PATH. Install it: npm i -g @openai/codex",
    "not_chatgpt": "Sign in to Codex CLI with a ChatGPT account (run `codex`)",
    "server_exit": "Codex app-server exited", "codex_error": "Codex error",
    "timeout": "Codex did not answer in 20 seconds"
}


def t(key: str, **values) -> str:
    text = STRINGS[key]
    return text.format(**values) if values else text
