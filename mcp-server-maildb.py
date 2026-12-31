#!/usr/bin/env python3
"""MCP-Server für Mailcow (SQLite), Gmail & iCloud (IMAP) – nur Lesezugriff.

Konfiguration ausschließlich über Umgebungsvariablen:
  GMAIL_USER,  GMAIL_APP_PASSWORD
  ICLOUD_USER, ICLOUD_APP_PASSWORD
  MAILCOW_DB   (Pfad zur SQLite-Datei)

stdin/stdout gehören dem MCP-Protokoll: hier nie input() oder print() verwenden.
"""

import imaplib
import json
import os
import re
import sqlite3
from contextlib import closing, contextmanager
from email import message_from_bytes
from email.header import decode_header, make_header
from pathlib import Path
from typing import Any

from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

DEFAULT_MAILCOW_DB = "/home/administrator/.devai/workspaces/db/mailcow.sqlite"
MAX_ROWS = 500
MAX_MESSAGES = 100
IMAP_TIMEOUT = 30

ACCOUNTS = {
    "gmail": ("Gmail", "imap.gmail.com", "GMAIL_USER", "GMAIL_APP_PASSWORD"),
    "icloud": ("iCloud", "imap.mail.me.com", "ICLOUD_USER", "ICLOUD_APP_PASSWORD"),
}

server = MCPServer("maildb-mcp")


def _to_json(data: Any) -> str:
    return json.dumps(data, indent=2, ensure_ascii=False, default=str)


def _clamp(value: int, maximum: int) -> int:
    return max(1, min(value, maximum))


# ——— Mailcow SQLite ————————————————————————————————————
_ALLOWED_ACTIONS = {
    sqlite3.SQLITE_SELECT,
    sqlite3.SQLITE_READ,
    sqlite3.SQLITE_FUNCTION,
    sqlite3.SQLITE_RECURSIVE,
}


def _authorize(action: int, *_: Any) -> int:
    """Lässt nur Lesezugriffe zu (kein INSERT, ATTACH, PRAGMA, ...)."""
    return sqlite3.SQLITE_OK if action in _ALLOWED_ACTIONS else sqlite3.SQLITE_DENY


def _query(sql: str, params: tuple = ()) -> list[dict[str, Any]]:
    path = Path(os.environ.get("MAILCOW_DB") or DEFAULT_MAILCOW_DB).expanduser().resolve()
    if not path.is_file():
        raise ToolError(f"Mailcow-Datenbank nicht gefunden: {path} (MAILCOW_DB setzen)")
    try:
        with closing(sqlite3.connect(f"{path.as_uri()}?mode=ro", uri=True)) as conn:
            conn.row_factory = sqlite3.Row
            conn.set_authorizer(_authorize)
            return [dict(row) for row in conn.execute(sql, params).fetchmany(MAX_ROWS)]
    except (sqlite3.Error, sqlite3.Warning) as e:
        raise ToolError(f"SQLite-Fehler: {e}") from e


# ——— IMAP ——————————————————————————————————————————————
@contextmanager
def _imap(account: str):
    label, host, user_var, password_var = ACCOUNTS[account]
    user = os.environ.get(user_var, "").strip()
    # App-Passwörter werden teils mit Leerzeichen angezeigt, gelten aber ohne.
    password = "".join(os.environ.get(password_var, "").split())
    if not user or not password:
        raise ToolError(f"{label} ist nicht konfiguriert: {user_var} und {password_var} setzen")
    try:
        with imaplib.IMAP4_SSL(host, 993, timeout=IMAP_TIMEOUT) as mail:
            mail.login(user, password)
            yield mail
    except (imaplib.IMAP4.error, OSError) as e:
        raise ToolError(f"{label}-IMAP-Fehler: {e}") from e


def _quote(value: str) -> str:
    if re.search(r"[\r\n\0]", value):
        raise ToolError("Zeilenumbrüche und Nullbytes sind nicht erlaubt")
    return '"' + value.replace("\\", "\\\\").replace('"', '\\"') + '"'


def _check(typ: str, data: list) -> list:
    if typ != "OK":
        raise imaplib.IMAP4.error(f"{typ}: {data}")
    return data


_LIST_LINE = re.compile(r'\([^)]*\) (?:"(?:\\.|[^"])*"|NIL) (.+)$')


def _folder_name(line: Any) -> str | None:
    if isinstance(line, tuple):  # Name als IMAP-Literal
        return line[1].decode("utf-8", "replace")
    if not line:
        return None
    match = _LIST_LINE.match(line.decode("utf-8", "replace"))
    if not match:
        return None
    name = match.group(1)
    if name.startswith('"') and name.endswith('"'):
        name = re.sub(r"\\(.)", r"\1", name[1:-1])
    return name


def _header(value: str | None) -> str | None:
    if value is None:
        return None
    try:
        return str(make_header(decode_header(value)))
    except (LookupError, ValueError):
        return str(value)


def _list_folders(account: str) -> list[str]:
    with _imap(account) as mail:
        names = map(_folder_name, _check(*mail.list()))
        return [name for name in names if name]


def _search(account: str, query: str, folder: str, limit: int) -> list[dict[str, Any]]:
    quoted_query, quoted_folder = _quote(query), _quote(folder)
    with _imap(account) as mail:
        _check(*mail.select(quoted_folder, readonly=True))
        if query.isascii():
            data = _check(*mail.search(None, "BODY", quoted_query))
        else:  # Umlaute müssen als UTF-8-Literal gesendet werden
            mail.literal = query.encode("utf-8")
            data = _check(*mail.search("UTF-8", "BODY"))
        ids = (data[0] or b"").split()[-_clamp(limit, MAX_MESSAGES):]
        messages = []
        for eid in reversed(ids):  # neueste zuerst
            parts = _check(
                *mail.fetch(eid.decode(), "(BODY.PEEK[HEADER.FIELDS (FROM TO SUBJECT DATE)])")
            )
            raw = next((part[1] for part in parts if isinstance(part, tuple)), None)
            if raw is None:
                continue
            msg = message_from_bytes(raw)
            messages.append({
                "from": _header(msg["From"]),
                "to": _header(msg["To"]),
                "subject": _header(msg["Subject"]),
                "date": msg["Date"],
                "id": eid.decode(),
            })
        return messages


# ——— Tools —————————————————————————————————————————————
@server.tool()
def sqlite_query(query: str) -> str:
    """Führt ein SELECT auf der Mailcow-SQLite aus (nur lesend, max. 500 Zeilen)."""
    return _to_json(_query(query))


@server.tool()
def list_mailboxes() -> str:
    """Listet Mailcow-Mailboxen."""
    return _to_json(_query("SELECT username, mailbox, active FROM mailbox"))


@server.tool()
def mailbox_messages(username: str, limit: int = 20) -> str:
    """Letzte N Nachrichten einer Mailbox (username als Präfix)."""
    prefix = re.sub(r"([\\%_])", r"\\\1", username)
    return _to_json(_query(
        r"SELECT * FROM log_mail WHERE username LIKE ? ESCAPE '\' ORDER BY time DESC LIMIT ?",
        (prefix + "%", _clamp(limit, MAX_ROWS)),
    ))


@server.tool()
def list_gmail_folders() -> str:
    """Gmail-Ordner auflisten."""
    return _to_json(_list_folders("gmail"))


@server.tool()
def search_gmail(query: str, folder: str = "INBOX", limit: int = 20) -> str:
    """Sucht im Text von Gmail-Nachrichten (neueste zuerst, max. 100)."""
    return _to_json(_search("gmail", query, folder, limit))


@server.tool()
def list_icloud_folders() -> str:
    """iCloud-Ordner auflisten."""
    return _to_json(_list_folders("icloud"))


@server.tool()
def search_icloud(query: str, folder: str = "INBOX", limit: int = 20) -> str:
    """Sucht im Text von iCloud-Nachrichten (neueste zuerst, max. 100)."""
    return _to_json(_search("icloud", query, folder, limit))


if __name__ == "__main__":
    server.run()
