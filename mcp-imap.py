#!/usr/bin/env python3
"""IMAP-Abfragen für Gmail & iCloud (nur Lesezugriff)."""

import imaplib
import email
import os
from typing import Any


class IMAPClient:
    def __init__(self, user: str, password: str, host: str, port: int = 993):
        self.user = user
        self.password = password
        self.host = host
        self.port = port
        self.mail = None

    def connect(self):
        self.mail = imaplib.IMAP4_SSL(self.host, self.port)
        self.mail.login(self.user, self.password)
        return self

    def list_folders(self) -> list[str]:
        if not self.mail:
            self.connect()
        typ, data = self.mail.list()
        if typ != "OK":
            return []
        return [line.decode().split(' "/" ')[1] for line in data]

    def select_folder(self, folder: str = "INBOX"):
        if not self.mail:
            self.connect()
        self.mail.select(folder)

    def search(self, query: str, limit: int = 20) -> list[dict[str, Any]]:
        """Suche in Mailbox mit Limit."""
        if not self.mail:
            self.connect()
        typ, data = self.mail.search(None, 'BODY', query)
        if typ != "OK":
            return []
        ids = data[0].split()[-limit:]
        msgs = []
        for eid in reversed(ids):
            typ, data = self.mail.fetch(eid, "(RFC822)")
            if typ != "OK":
                continue
            msg = email.message_from_bytes(data[0][1])
            msgs.append({
                "from": msg["From"],
                "to": msg["To"],
                "subject": msg["Subject"],
                "date": msg["Date"],
                "id": eid.decode(),
            })
        return msgs

    def close(self):
        if self.mail:
            self.mail.close()
            self.mail.logout()


def get_gmail_client() -> IMAPClient:
    user = os.environ.get("GMAIL_USER")
    pwd = os.environ.get("GMAIL_PASS")
    if not user or not pwd:
        raise RuntimeError("GMAIL_USER & GMAIL_PASS required")
    return IMAPClient(user, pwd, "imap.gmail.com")


def get_icloud_client() -> IMAPClient:
    user = os.environ.get("ICLOUD_USER")
    pwd = os.environ.get("ICLOUD_PASS")
    if not user or not pwd:
        raise RuntimeError("ICLOUD_USER & ICLOUD_PASS required")
    return IMAPClient(user, pwd, "imap.mail.me.com")


# ——— Direkte Abfragen (ohne MCP) ————————————————————————————

def search_gmail(query: str, folder: str = "INBOX", limit: int = 20) -> list[dict[str, Any]]:
    """Gmail-Suche."""
    client = get_gmail_client()
    client.select_folder(folder)
    result = client.search(query, limit)
    client.close()
    return result


def search_icloud(query: str, folder: str = "INBOX", limit: int = 20) -> list[dict[str, Any]]:
    """iCloud-Suche."""
    client = get_icloud_client()
    client.select_folder(folder)
    result = client.search(query, limit)
    client.close()
    return result


if __name__ == "__main__":
    import json
    # Test-Gmail
    try:
        print("Gmail-Ordner:", json.dumps(get_gmail_client().list_folders(), indent=2))
    except Exception as e:
        print(f"Gmail Error: {e}")
    # Test-iCloud
    try:
        print("iCloud-Ordner:", json.dumps(get_icloud_client().list_folders(), indent=2))
    except Exception as e:
        print(f"iCloud Error: {e}")
