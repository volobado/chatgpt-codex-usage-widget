# ChatGPT Codex Usage

A small always-on-top desktop widget for **OpenAI Codex CLI** with a ChatGPT
subscription: how much of your **5-hour and weekly limits** is left, when each
window resets, how many tokens your last session used, and how full its
**context window** is. It also sits in the tray as a ring that empties as you
burn through the tightest limit.

![Full and compact view](docs/screenshot.png)

- **Real numbers, official channel.** The widget starts `codex app-server` and
  asks it the same JSON-RPC questions Codex itself uses (`account/read`,
  `account/rateLimits/read`). No scraping of chatgpt.com, no cookies, no reading
  or copying your auth tokens.
- **Tokens and context** come from the newest `token_count` event in your local
  session logs (`~/.codex/sessions`). Nothing leaves your machine.
- **Pure Python standard library.** No `pip install` of anything: Tkinter for
  the window, `ctypes` for the tray icon and rounded corners.
- Compact mode, always-on-top pin, hide to tray, remembers its position,
  refreshes every minute. English and Russian interface.

## Requirements

- Windows 10 or 11
- Python 3.10+ from [python.org](https://www.python.org/downloads/) (Tkinter included)
- [Codex CLI](https://github.com/openai/codex), signed in with a ChatGPT account:

  ```
  npm i -g @openai/codex
  codex          # choose "Sign in with ChatGPT" once
  ```

API-key logins have no subscription limits to show; the widget says so.

## Run

Download or clone the repository, then double-click **`Codex Usage.pyw`**.

Or from a terminal:

```
git clone https://github.com/volobado/chatgpt-codex-usage-widget
cd chatgpt-codex-usage-widget
pythonw -m codex_usage
```

Desktop shortcut with the icon (add `-Startup` to also start it with Windows):

```
powershell -ExecutionPolicy Bypass -File scripts\install.ps1
```

Or install it as a command: `pip install .` then `codex-usage-widget`.

### Options

| | |
|---|---|
| `--lang en` / `--lang ru` | Interface language. Default: Windows display language. Also `CODEX_USAGE_LANG`. |
| `CODEX_USAGE_EFFECTS=0` | Turn off the star-field animation in the title bar. |
| `CODEX_HOME` | Where Codex keeps its sessions, if not `~/.codex`. |

Launching it a second time just brings up the window that is already running.
Window position and mode are kept in `%APPDATA%\codex-usage-widget\ui.json`.

## Controls

| Button | |
|---|---|
| 📌 | Keep on top of other windows |
| ▭ | Compact / full view |
| — | Hide to tray (click the tray ring to bring it back; right-click for the menu) |
| ✕ | Quit |
| ↻ | Refresh now |

Windows 11 puts new tray icons under the `^` overflow arrow; drag the ring onto
the taskbar to keep it visible.

## How it works

```
codex_usage/
  source.py   codex app-server over stdio JSON-RPC; session log reader
  widget.py   the window, refresh loop, compact mode, saved position
  theme.py    palette, star-field title bar, gauge bars, single-instance lock
  tray.py     tray icon drawn as a gauge (Win32 via ctypes)
  chrome.py   rounded corners for the borderless window
  i18n.py     English and Russian strings
```

The look is shared with its sibling, [Lagrange - Gemini CLI (agy) Usage](https://github.com/volobado/antigravity-gemini-usage-widget).
`python scripts/make_icon.py` rebuilds the icon, `python scripts/make_screenshot.py`
rebuilds the screenshot from demo data (needs Pillow).

Not affiliated with OpenAI. "ChatGPT" and "Codex" are trademarks of OpenAI.

## License

MIT
