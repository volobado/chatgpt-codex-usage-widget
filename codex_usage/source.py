"""
Where the numbers come from.

Limits: `codex app-server` over stdio JSON-RPC, the same channel Codex itself uses
(`account/read`, `account/rateLimits/read`). No scraping, no tokens touched.
Tokens and context: the newest `token_count` event in ~/.codex/sessions.
"""

from datetime import date, timedelta
import json
import os
from pathlib import Path
import queue
import shutil
import subprocess
import threading
import time

from .strings import t


def codex_command():
    executable = shutil.which("codex.exe")
    if executable:
        return [executable]
    shim = shutil.which("codex.cmd")
    if shim:
        entry = Path(shim).parent / "node_modules/@openai/codex/bin/codex.js"
        node = shutil.which("node.exe")
        if node and entry.is_file():
            return [node, str(entry)]
        return [os.environ.get("COMSPEC", "cmd.exe"), "/d", "/c", shim]
    raise RuntimeError(t("no_cli"))


def read_account():
    with subprocess.Popen(
        [*codex_command(), "app-server", "--listen", "stdio://"],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
        encoding="utf-8", errors="replace", creationflags=subprocess.CREATE_NO_WINDOW,
    ) as process:
        messages = queue.Queue()

        def read():
            for line in process.stdout:
                try:
                    messages.put(json.loads(line))
                except ValueError:
                    continue
            messages.put(None)

        def send(message):
            process.stdin.write(json.dumps(message) + "\n")
            process.stdin.flush()

        deadline = time.monotonic() + 20

        def receive(request_id):
            while True:
                timeout = deadline - time.monotonic()
                if timeout <= 0:
                    raise queue.Empty
                reply = messages.get(timeout=timeout)
                if reply is None:
                    raise RuntimeError(t("server_exit"))
                if reply.get("id") == request_id:
                    if "error" in reply:
                        raise RuntimeError(reply["error"].get("message", t("codex_error")))
                    return reply["result"]

        threading.Thread(target=read, daemon=True).start()
        try:
            send({"id": 1, "method": "initialize", "params": {
                "clientInfo": {"name": "codex_usage_widget", "version": "1.0"}}})
            receive(1)
            send({"method": "initialized"})
            send({"id": 2, "method": "account/read", "params": {"refreshToken": False}})
            account = receive(2).get("account") or {}
            if account.get("type") != "chatgpt":
                raise RuntimeError(t("not_chatgpt"))
            send({"id": 3, "method": "account/rateLimits/read"})
            return account, receive(3)
        except queue.Empty:
            raise RuntimeError(t("timeout")) from None
        finally:
            process.kill()


def recent_tokens():
    home = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex")
    current = date.today()
    paths = []
    for days_ago in range(3):
        folder = home / "sessions" / (current - timedelta(days=days_ago)).strftime("%Y/%m/%d")
        paths.extend((path.stat().st_mtime, path) for path in folder.glob("*.jsonl"))
    # Newest file first: the first token_count found is the latest one.
    for _, path in sorted(paths, reverse=True):
        with path.open("rb") as stream:
            size = stream.seek(0, os.SEEK_END)
            stream.seek(max(0, size - 512 * 1024))
            for line in reversed(stream.readlines()):
                if b'"token_count"' not in line:
                    continue
                try:
                    event = json.loads(line)
                except ValueError:
                    continue
                payload = event.get("payload", {})
                if event.get("type") == "event_msg" and payload.get("type") == "token_count":
                    if payload.get("info"):
                        return payload["info"]
    return {}
