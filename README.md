# maildb-mcp

MCP-Server für **Mailcow**, **Gmail** und **iCloud** (nur Lesezugriff).

## Features
- SQLite-Abfragen für Mailcow
- IMAP-Zugriff auf Gmail & iCloud (App-Passwörter über Umgebungsvariablen)
- Installer schreibt keine Passwörter in die Claude-Konfiguration

## Installation

### Für Claude Code (iOS/Cloud)
Führe in Claude Code (Terminal) aus:
```bash
curl -fsSL https://raw.githubusercontent.com/DevDealer05/maildb-mcp/master/install.sh | bash
```

Der Installer legt eine eigene Python-Umgebung unter `~/.claude/maildb-venv` an
und registriert den Server mit `claude mcp add`. Prüfen mit `claude mcp list`.

### Zugangsdaten
Vor dem Start von Claude Code als Umgebungsvariablen setzen:

| Variable | Bedeutung |
|----------|-----------|
| `GMAIL_USER`, `GMAIL_APP_PASSWORD` | Gmail-Adresse und App-Passwort |
| `ICLOUD_USER`, `ICLOUD_APP_PASSWORD` | iCloud-Adresse und app-spezifisches Passwort |
| `MAILCOW_DB` | Pfad zur Mailcow-SQLite (optional) |

Nicht konfigurierte Konten melden erst beim Aufruf einen Fehler; der Rest funktioniert.

### Manuelles Setup
```bash
pip install "mcp>=2,<3"
claude mcp add --scope user maildb -- python3 /pfad/zu/mcp-server-maildb.py
```

## Tools

| Tool | Beschreibung |
|------|--------------|
| `sqlite_query` | SELECT auf Mailcow SQLite |
| `list_mailboxes` | Mailcow-Mailboxen auflisten |
| `mailbox_messages` | Letzte N Nachrichten einer Mailbox |
| `list_gmail_folders` | Gmail-Ordner auflisten |
| `search_gmail` | In Gmail suchen |
| `list_icloud_folders` | iCloud-Ordner auflisten |
| `search_icloud` | In iCloud suchen |

## Sicherheit
- SQLite wird schreibgeschützt geöffnet; nur `SELECT` ist erlaubt
- IMAP-Ordner werden schreibgeschützt geöffnet; Mails werden nicht als gelesen markiert
- App-Passwörter nie ins Repository einchecken

## Repo
https://github.com/DevDealer05/maildb-mcp
