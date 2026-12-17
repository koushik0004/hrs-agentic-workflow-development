import asyncio
import json
import os
from pathlib import Path
from typing import Any
from fastmcp import Client
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parents[3]
load_dotenv(BASE_DIR / ".env")

MCP_SERVER_URL = os.getenv("MCP_SERVER_URL", "http://localhost:3001/mcp")

async def _call_tool_async(tool_name: str, arguments: dict[str, Any]) -> dict[str, Any]:
    async with Client(MCP_SERVER_URL) as client:
        result = await client.call_tool(tool_name, arguments)
        # FastMCP returns content blocks; extract first text/JSON payload
        if hasattr(result, "content") and result.content:
            text = result.content[0].text
            return json.loads(text) if isinstance(text, str) else text
        return {"ok": False, "error_code": 500, "error": "Empty response from MCP server."}

def call_mcp_tool(tool_name: str, arguments: dict[str, Any]) -> dict[str, Any]:
    """Sync wrapper for LangGraph nodes to invoke the FastMCP HTTP server."""
    return asyncio.run(_call_tool_async(tool_name, arguments))