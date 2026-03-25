import sys
from mcp.server.fastmcp import FastMCP

def register_messaging_tools(mcp: FastMCP, db_path: str):
    from mcp_broker.db import insert_message, get_messages, mark_read

    @mcp.tool()
    def a2a_send(to_ai: str, content: str, from_ai: str) -> dict:
        """Send a message to another AI agent."""
        msg_id = insert_message(db_path, from_ai, to_ai, content)
        print(f"[BROKER] a2a_send: {from_ai}->{to_ai} msg={msg_id}", file=sys.stderr)
        return {"message_id": msg_id, "ok": True}

    @mcp.tool()
    def a2a_receive(my_name: str) -> list:
        """Get and mark as read all unread messages for this AI."""
        msgs = get_messages(db_path, my_name, unread_only=True)
        if msgs:
            mark_read(db_path, [m["id"] for m in msgs])
        print(f"[BROKER] a2a_receive: {my_name} got {len(msgs)} msgs", file=sys.stderr)
        return msgs

