"""
Interface strings, English and Russian.

The language comes from `--lang`, then the CODEX_USAGE_LANG variable, then the
Windows display language; anything unknown falls back to English.
"""

from __future__ import annotations

import ctypes
import os

STRINGS = {
    "en": {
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
        "timeout": "Codex did not answer in 20 seconds",
    },
    "ru": {
        "show": "Показать", "pin": "Поверх окон", "refresh": "Обновить", "quit": "Выход",
        "hide": "Спрятать в трей", "compact": "Компактно / полностью", "close": "Закрыть",
        "loading": "Загрузка…", "updating": "Обновление…", "updated": "Обновлено {time}",
        "no_windows": "Codex не вернул окна лимитов",
        "last_session": "Последняя сессия Codex",
        "tokens": "Вход {input:,}  ·  Выход {output:,}",
        "context": "Контекст ≈ {share:.0%}  ·  {used:,} / {size:,}",
        "tray_left": "Codex · осталось {share:.0%}", "tray_error": "Codex · ошибка обновления",
        "hours": "{n:g} ч", "days": "{n:g} д", "minutes": "{n:g} мин", "limit": "лимит",
        "no_cli": "Codex CLI не найден в PATH. Установка: npm i -g @openai/codex",
        "not_chatgpt": "Войдите в Codex CLI через аккаунт ChatGPT (команда `codex`)",
        "server_exit": "Сервер Codex завершился", "codex_error": "Ошибка Codex",
        "timeout": "Codex не ответил за 20 секунд",
    },
}

_language = "en"


def system_language() -> str:
    try:
        lang_id = ctypes.windll.kernel32.GetUserDefaultUILanguage()
    except (AttributeError, OSError):
        lang_id = 0
    return "ru" if lang_id & 0x3FF == 0x19 else "en"


def set_language(choice: str | None) -> None:
    global _language
    choice = (choice or os.environ.get("CODEX_USAGE_LANG") or system_language()).lower()
    _language = choice if choice in STRINGS else "en"


def t(key: str, **values) -> str:
    text = STRINGS[_language].get(key) or STRINGS["en"][key]
    return text.format(**values) if values else text
