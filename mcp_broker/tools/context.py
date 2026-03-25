import sys
from mcp.server.fastmcp import FastMCP

def register_context_tools(mcp: FastMCP, db_path: str):
    from mcp_broker.db import set_context, get_context

    @mcp.tool()
    def set_shared_context(key: str, value: str) -> dict:
        """Set a value in the shared A2A context."""
        set_context(db_path, key, value)
        print(f"[BROKER] set_context: {key}", file=sys.stderr)
        return {"key": key, "ok": True}

    @mcp.tool()
    def get_shared_context(key: str) -> dict:
        """Get a value from the shared A2A context."""
        val = get_context(db_path, key)
        print(f"[BROKER] get_context: {key} found={val is not None}", file=sys.stderr)
        return {"key": key, "value": val}
