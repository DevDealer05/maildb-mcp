#!/usr/bin/env bash
set -euo pipefail

# Anderen Branch testen: MAILDB_REF=<branch> bash install.sh
REF="${MAILDB_REF:-master}"
CONFIG_DIR="$HOME/.claude"
SERVER="$CONFIG_DIR/mcp-server-maildb.py"
VENV="$CONFIG_DIR/maildb-venv"

echo "📦 MailDB-MCP für Claude Code installieren..."
command -v claude >/dev/null || { echo "❌ 'claude' nicht gefunden." >&2; exit 1; }
mkdir -p "$CONFIG_DIR"

echo "➡️ MCP-Server herunterladen ($REF)..."
curl -fsSL "https://raw.githubusercontent.com/DevDealer05/maildb-mcp/$REF/mcp-server-maildb.py" \
  -o "$SERVER.tmp"
mv "$SERVER.tmp" "$SERVER"

echo "🐍 Python-Umgebung einrichten..."
python3 -m venv "$VENV"
"$VENV/bin/python" -m pip install --quiet --disable-pip-version-check "mcp>=2,<3"

echo "📝 Server in Claude Code registrieren..."
# Nur Platzhalter eintragen: Claude Code setzt die Werte beim Start ein,
# Passwörter landen so nicht in der Konfiguration.
claude mcp remove --scope user maildb </dev/null >/dev/null 2>&1 || true
claude mcp add --scope user maildb \
  -e 'GMAIL_USER=${GMAIL_USER:-}' \
  -e 'GMAIL_APP_PASSWORD=${GMAIL_APP_PASSWORD:-}' \
  -e 'ICLOUD_USER=${ICLOUD_USER:-}' \
  -e 'ICLOUD_APP_PASSWORD=${ICLOUD_APP_PASSWORD:-}' \
  -e 'MAILCOW_DB=${MAILCOW_DB:-}' \
  -- "$VENV/bin/python" "$SERVER" </dev/null

echo "✅ Fertig. Zugangsdaten als Umgebungsvariablen setzen (siehe README) und Claude neu starten."
