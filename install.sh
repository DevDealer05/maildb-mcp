#!/usr/bin/env bash
set -e

echo "📦 MailDB-MCP installieren für Claude Code (iOS/Cloud)..."

CONFIG_DIR="$HOME/.claude"
mkdir -p "$CONFIG_DIR"

echo "➡️ MCP-Server herunterladen..."
# TODO: Ersetze dies durch deine GitHub Raw-URL
curl -L "https://raw.githubusercontent.com/<DEIN_GITHUB>/maildb-mcp/main/mcp-server-maildb.py" \
  -o "$CONFIG_DIR/mcp-server-maildb.py"
chmod +x "$CONFIG_DIR/mcp-server-maildb.py"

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

echo "🐍 Python-Abhängigkeiten prüfen..."
if ! python3 -c "import mcp, pydantic" 2>/dev/null; then
  echo "⚠️ Installiere Abhängigkeiten..."
  pip3 install mcp pydantic || pip install mcp pydantic
fi

echo "✅ MailDB-MCP installiert. Starte Claude neu."
