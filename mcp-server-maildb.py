#!/usr/bin/env python3
"""MCP-Server für Mailcow, Gmail & iCloud (interaktive App-Password-Abfrage)."""

import asyncio
import json
import os
import getpass
import imaplib
import sqlite3
from typing import Any
from email import message_from_bytes

from mcp.server import Server
from mcp.types import TextContent


# ——— Interaktive Credential-Abfrage ———————————————————
def _ask_credential(name: str, kind: str) -> tuple[str, str]:
    """Fragt interaktiv User + App-Password (nicht im Klartext speichern)."""
    user = input(f"{kind} — Benutzername ({name}): ").strip()
    if not user:
        user = name
    pwd = getpass.getpass(f"{kind} — App-Password für {user}: ")
    return user, pwd


class MailDBContext:
    def __init__(self):
        # Mailcow (nur DB-Pfad fest, Credentials nicht nötig für SQLite)
        self.mailcow_db = "/home/administrator/.devai/workspaces/db/mailcow.sqlite"

        # Gmail (interaktiv)
        self.gmail_user, self.gmail_pass = _ask_credential(
            os.environ.get("GMAIL_USER", "deine@gmail.com"), "Gmail"
        )

        # iCloud (interaktiv)
        self.icloud_user, self.icloud_pass = _ask_credential(
            os.environ.get("ICLOUD_USER", "deine@icloud.com"), "iCloud"
        )

    # ——— Mailcow SQLite ————————————————————————————————
    def query_sqlite(self, query: str) -> list[dict[str, Any]]:
        try:
            conn = sqlite3.connect(self.mailcow_db)
            conn.row_factory = sqlite3.Row
            cur = conn.cursor()
            cur.execute(query)
            rows = cur.fetchall()
            conn.close()
            return [dict(r) for r in rows]
        except Exception as e:
            return [{"error": str(e)}]

    def list_mailboxes(self) -> list[dict[str, Any]]:
        return self.query_sqlite("SELECT username, mailbox, active FROM mailbox;")

    def mailbox_messages(self, username: str, limit: int = 20) -> list[dict[str, Any]]:
        return self.query_sqlite(
            f"SELECT * FROM log_mail WHERE username LIKE '{username}%' ORDER BY time DESC LIMIT {limit};"
        )

    # ——— Gmail IMAP ———————————————————————————————————————
    def _imap_connect_gmail(self):
        mail = imaplib.IMAP4_SSL("imap.gmail.com", 993)
        mail.login(self.gmail_user, self.gmail_pass)
        return mail

    def list_gmail_folders(self):
        mail = self._imap_connect_gmail()
        mail.list()
        return [line.decode().split(' "/" ')[1] for line in mail.list()[1]]

    def search_gmail(self, query: str, folder: str = "INBOX", limit: int = 20):
        mail = self._imap_connect_gmail()
        mail.select(folder)
        typ, data = mail.search(None, 'BODY', query)
        ids = data[0].split()[-limit:]
        msgs = []
        for eid in ids:
            typ, data = mail.fetch(eid, "(RFC822)")
            msg = message_from_bytes(data[0][1])
            msgs.append({
                "from": msg["From"],
                "to": msg["To"],
                "subject": msg["Subject"],
                "date": msg["Date"],
                "id": eid.decode(),
            })
        return msgs

    # ——— iCloud IMAP ———————————————————————————————————————
    def _imap_connect_icloud(self):
        mail = imaplib.IMAP4_SSL("imap.mail.me.com", 993)
        mail.login(self.icloud_user, self.icloud_pass)
        return mail

    def list_icloud_folders(self):
        mail = self._imap_connect_icloud()
        mail.list()
        return [line.decode().split(' "/" ')[1] for line in mail.list()[1]]

    def search_icloud(self, query: str, folder: str = "INBOX", limit: int = 20):
        mail = self._imap_connect_icloud()
        mail.select(folder)
        typ, data = mail.search(None, 'BODY', query)
        ids = data[0].split()[-limit:]
        msgs = []
        for eid in ids:
            typ, data = mail.fetch(eid, "(RFC822)")
            msg = message_from_bytes(data[0][1])
            msgs.append({
                "from": msg["From"],
                "to": msg["To"],
                "subject": msg["Subject"],
                "date": msg["Date"],
                "id": eid.decode(),
            })
        return msgs


server = Server("maildb-mcp")
ctx: MailDBContext | None = None


@server.list_tools()
async def list_tools():
    global ctx
    if not ctx:
        ctx = MailDBContext()
    return [
        {
            "name": "sqlite_query",
            "description": "Führt SELECT auf Mailcow SQLite aus.",
            "inputSchema": {"type": "object", "properties": {"query": {"type": "string"}}, "required": ["query"]},
        },
        {
            "name": "list_mailboxes",
            "description": "Listet Mailcow-Mailboxen.",
            "inputSchema": {"type": "object", "properties": {}},
        },
        {
            "name": "mailbox_messages",
            "description": "Letzte N Nachrichten einer Mailbox.",
            "inputSchema": {
                "type": "object",
                "properties": {"username": {"type": "string"}, "limit": {"type": "integer"}},
                "required": ["username"],
            },
        },
        {
            "name": "list_gmail_folders",
            "description": "Gmail-Ordner auflisten.",
            "inputSchema": {"type": "object", "properties": {}},
        },
        {
            "name": "search_gmail",
            "description": "Suche in Gmail (Body-Text, Ordner, Limit).",
            "inputSchema": {
                "type": "object",
                "properties": {"query": {"type": "string"}, "folder": {"type": "string"}, "limit": {"type": "integer"}},
                "required": ["query"],
            },
        },
        {
            "name": "list_icloud_folders",
            "description": "iCloud-Ordner auflisten.",
            "inputSchema": {"type": "object", "properties": {}},
        },
        {
            "name": "search_icloud",
            "description": "Suche in iCloud.",
            "inputSchema": {
                "type": "object",
                "properties": {"query": {"type": "string"}, "folder": {"type": "string"}, "limit": {"type": "integer"}},
                "required": ["query"],
            },
        },
    ]


@server.call_tool()
async def call_tool(name: str, arguments: dict[str, Any]):
    global ctx
    if not ctx:
        ctx = MailDBContext()

    try:
        if name == "sqlite_query":
            return [TextContent(type="text", text=json.dumps(ctx.query_sqlite(arguments["query"]), indent=2))]
        elif name == "list_mailboxes":
            return [TextContent(type="text", text=json.dumps(ctx.list_mailboxes(), indent=2))]
        elif name == "mailbox_messages":
            return [TextContent(type="text", text=json.dumps(ctx.mailbox_messages(arguments["username"], arguments.get("limit", 20)), indent=2))]
        elif name == "list_gmail_folders":
            return [TextContent(type="text", text=json.dumps(ctx.list_gmail_folders(), indent=2))]
        elif name == "search_gmail":
            return [TextContent(type="text", text=json.dumps(ctx.search_gmail(arguments["query"], arguments.get("folder", "INBOX"), arguments.get("limit", 20)), indent=2))]
        elif name == "list_icloud_folders":
            return [TextContent(type="text", text=json.dumps(ctx.list_icloud_folders(), indent=2))]
        elif name == "search_icloud":
            return [TextContent(type="text", text=json.dumps(ctx.search_icloud(arguments["query"], arguments.get("folder", "INBOX"), arguments.get("limit", 20)), indent=2))]
        else:
            return [TextContent(type="text", text=f"Unbekanntes Tool: {name}")]
    except Exception as e:
        return [TextContent(type="text", text=f"Fehler: {e}")]


async def main():
    await server.run()


if __name__ == "__main__":
    asyncio.run(main())
