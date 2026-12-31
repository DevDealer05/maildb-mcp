# maildb-mcp

MCP-Server für **Mailcow**, **Gmail** und **iCloud** (nur Lesezugriff).

## Features
- SQLite-Abfragen für Mailcow
- IMAP-Zugriff auf Gmail & iCloud (App-Password-Abfrage interaktiv)
- Keine Passwörter im Klartext gespeichert

## Installation

### Für Claude Code (iOS/Cloud)
Führe in Claude Code (Terminal) aus:
```bash
curl -fsSL https://raw.githubusercontent.com/DevDealer05/maildb-mcp/master/install.sh | bash
```

### Manuelles Setup
1. Kopiere `mcp-server-maildb.py` nach `$HOME/.claude/`
2. Erstelle `$HOME/.claude/mcp_config.json`:
   ```json
   {
     "mcpServers": {
       "maildb": {
         "command": "python3",
         "args": ["$HOME/.claude/mcp-server-maildb.py"],
         "env": {
           "GMAIL_USER": "deine@gmail.com",
           "ICLOUD_USER": "deine@icloud.com"
         }
       }
     }
   }
   ```
3. Abhängigkeiten installieren:
   ```bash
   pip install mcp pydantic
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
- App-Passwords nur für IMAP-Zugriff (kein Root-Zugriff)
- Keine Passwörter speichern (nur Laufzeit-Context)

## Repo
https://github.com/DevDealer05/maildb-mcp
