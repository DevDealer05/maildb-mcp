#!/usr/bin/env python3
"""Einfacher MCP-Server für Mailcow SQLite & IMAP (Gmail/iCloud)."""

import asyncio
import json
import os
import sys
import imaplib
import sqlite3
from typing import Any
from email import message_from_bytes
from pathlib import Path
import importlib.util

# MCP Import
try:
    from mcp.server import Server
    from mcp.server.stdio import stdio_server
    from mcp.types import Tool, TextContent
    MCP_AVAILABLE = True
except ImportError:
    MCP_AVAILABLE = False
    print("mcp package not installed. Install with: pip install mcp pydantic", file=sys.stderr)
    sys.exit(1)


class MailContext:
    def __init__(self):
        self.mailcow_db = "/home/administrator/.devai/workspaces/db/mailcow.sqlite"
        self.gmail_user = os.environ.get("GMAIL_USER", "")
        self.gmail_pass = os.environ.get("GMAIL_PASS", "")
        self.icloud_user = os.environ.get("ICLOUD_USER", "")
        self.icloud_pass = os.environ.get("ICLOUD_PASS", "")


ctx = MailContext()


async def handle_initialize():
    """Handle MCP initialize request."""
    return {
        "protocolVersion": "2024-11-05",
        "capabilities": {
            "tools": {}
        },
        "serverInfo": {
            "name": "maildb-mcp",
            "version": "1.0.0"
        }
    }


async def handle_list_tools():
    """List available tools."""
    return {
        "tools": [
            {
                "name": "sqlite_query",
                "description": "Execute SELECT query on Mailcow SQLite.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "query": {"type": "string", "description": "SQL SELECT query"}
                    },
                    "required": ["query"]
                }
            },
            {
                "name": "list_mailboxes",
                "description": "List Mailcow mailboxes.",
                "inputSchema": {"type": "object", "properties": {}}
            },
            {
                "name": "mailbox_messages",
                "description": "Get last N messages from a mailbox.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "username": {"type": "string"},
                        "limit": {"type": "integer", "default": 20}
                    },
                    "required": ["username"]
                }
            },
            {
                "name": "search_gmail",
                "description": "Search Gmail messages.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "query": {"type": "string"},
                        "folder": {"type": "string", "default": "INBOX"},
                        "limit": {"type": "integer", "default": 20}
                    },
                    "required": ["query"]
                }
            },
            {
                "name": "search_icloud",
                "description": "Search iCloud messages.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "query": {"type": "string"},
                        "folder": {"type": "string", "default": "INBOX"},
                        "limit": {"type": "integer", "default": 20}
                    },
                    "required": ["query"]
                }
            }
        ]
    }


async def handle_call_tool(name: str, arguments: dict[str, Any]):
    """Call a tool."""
    try:
        if name == "sqlite_query":
            conn = sqlite3.connect(ctx.mailcow_db)
            conn.row_factory = sqlite3.Row
            cur = conn.cursor()
            cur.execute(arguments["query"])
            rows = cur.fetchall()
            conn.close()
            return {
                "content": [{"type": "text", "text": json.dumps([dict(r) for r in rows], indent=2)}]
            }
        elif name == "list_mailboxes":
            conn = sqlite3.connect(ctx.mailcow_db)
            conn.row_factory = sqlite3.Row
            cur = conn.cursor()
            cur.execute("SELECT username, mailbox, active FROM mailbox;")
            rows = cur.fetchall()
            conn.close()
            return {
                "content": [{"type": "text", "text": json.dumps([dict(r) for r in rows], indent=2)}]
            }
        elif name == "mailbox_messages":
            username = arguments["username"]
            limit = arguments.get("limit", 20)
            query = f"SELECT * FROM log_mail WHERE username LIKE '{username}%' ORDER BY time DESC LIMIT {limit};"
            conn = sqlite3.connect(ctx.mailcow_db)
            conn.row_factory = sqlite3.Row
            cur = conn.cursor()
            cur.execute(query)
            rows = cur.fetchall()
            conn.close()
            return {
                "content": [{"type": "text", "text": json.dumps([dict(r) for r in rows], indent=2)}]
            }
        elif name == "search_gmail":
            if not ctx.gmail_user or not ctx.gmail_pass:
                return {"content": [{"type": "text", "text": "Gmail credentials not configured."}]}
            try:
                result = mcp_imap.search_gmail(arguments["query"], arguments.get("folder", "INBOX"), arguments.get("limit", 20))
                return {"content": [{"type": "text", "text": json.dumps(result, indent=2)}]}
            except Exception as e:
                return {"content": [{"type": "text", "text": f"Gmail search error: {e}"}]}
        elif name == "search_icloud":
            if not ctx.icloud_user or not ctx.icloud_pass:
                return {"content": [{"type": "text", "text": "iCloud credentials not configured."}]}
            try:
                result = mcp_imap.search_icloud(arguments["query"], arguments.get("folder", "INBOX"), arguments.get("limit", 20))
                return {"content": [{"type": "text", "text": json.dumps(result, indent=2)}]}
            except Exception as e:
                return {"content": [{"type": "text", "text": f"iCloud search error: {e}"}]}
        else:
            return {"content": [{"type": "text", "text": f"Unknown tool: {name}"}]}
    except Exception as e:
        return {"content": [{"type": "text", "text": f"Error: {e}"}]}


async def main():
    """Main entry point."""
    print("Starting maildb-mcp server...")
    print("Use with Claude Code via claude.rc:", file=sys.stderr)
    print(json.dumps({
        "mcpServers": {
            "maildb": {
                "command": "python3",
                "args": ["/home/administrator/.devai/workspaces/maildb-mcp/mcp-server.py"],
                "env": {
                    "GMAIL_USER": "deine@gmail.com",
                    "ICLOUD_USER": "deine@icloud.com"
                }
            }
        }
    }, indent=2), file=sys.stderr)
    
    # Import mcp_imap modul
    spec = importlib.util.spec_from_file_location("mcp_imap", "/home/administrator/.devai/workspaces/maildb-mcp/mcp-imap.py")
    global mcp_imap
    mcp_imap = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mcp_imap)
    
    # Simple stdio loop
    while True:
        try:
            line = sys.stdin.readline().strip()
            if not line:
                continue
            msg = json.loads(line)
            method = msg.get("method")
            
            if method == "initialize":
                response = await handle_initialize()
            elif method == "tools/list":
                response = await handle_list_tools()
            elif method == "tools/call":
                response = await handle_call_tool(msg["params"]["name"], msg["params"]["arguments"])
            else:
                response = {"error": {"code": -32601, "message": "Method not found"}}
            
            response["id"] = msg.get("id")
            print(json.dumps(response), flush=True)
        except json.JSONDecodeError:
            continue
        except Exception as e:
            print(json.dumps({"error": {"code": -32603, "message": str(e)}}), flush=True)


if __name__ == "__main__":
    asyncio.run(main())
