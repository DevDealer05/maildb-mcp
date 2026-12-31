#!/bin/bash
# Install MailDB-MCP für Claude Code (iOS/Cloud)
# Führe dies in Claude Code (Terminal) aus: curl -fsSL https://raw.githubusercontent.com/DevDealer05/maildb-mcp/master/install.sh | bash

set -e

echo "📦 MailDB-MCP installieren..."

# Claude-Config-Verzeichnis
CONFIG_DIR="$HOME/.claude"
mkdir -p "$CONFIG_DIR"

# MCP-Server herunterladen (Gist-ID eintragen, wenn veröffentlicht)
echo "➡️ MCP-Server herunterladen..."
# TODO: Ersetze die URL durch deine Gist Raw-URL
curl -L "https://gist.githubusercontent.com/<DEIN_GITHUB_NAME>/mcp-server-maildb.py/raw/" \
  -o "$CONFIG_DIR/mcp-server-maildb.py"
chmod +x "$CONFIG_DIR/mcp-server-maildb.py"

# MCP-Konfiguration schreiben
echo "📝 MCP-Konfiguration schreiben..."
cat > "$CONFIG_DIR/mcp_config.json" << EOF
{
  "mcpServers": {
    "maildb": {
      "command": "python3",
      "args": ["$CONFIG_DIR/mcp-server-maildb.py"],
      "env": {
        "GMAIL_USER": "deine@gmail.com",
        "ICLOUD_USER": "deine@icloud.com"
      }
    }
  }
}
EOF

# Abhängigkeiten prüfen
echo "🐍 Python-Abhängigkeiten prüfen..."
if ! python3 -c "import mcp, pydantic" 2>/dev/null; then
  echo "⚠️ Installiere Abhängigkeiten..."
  pip3 install mcp pydantic
fi

echo "✅ MailDB-MCP installiert. starte Claude neu."
