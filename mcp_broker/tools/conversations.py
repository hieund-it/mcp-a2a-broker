import sys
from mcp.server.fastmcp import FastMCP

def register_conversation_tools(mcp: FastMCP, db_path: str):
    from mcp_broker.db_conversations import create_conversation, add_conversation_message, get_conversation_messages, get_open_conversations

    @mcp.tool()
    def ask_ai(to_ai: str, content: str, from_ai: str, topic: str = "A2A Query") -> dict:
        """Start or continue a threaded conversation with another AI."""
        import uuid
        conv_id = str(uuid.uuid4())[:8]
        create_conversation(db_path, conv_id, topic, from_ai)
        add_conversation_message(db_path, conv_id, from_ai, content, "question")
        print(f"[BROKER] ask_ai: {from_ai}->{to_ai} conv={conv_id}", file=sys.stderr)
        return {"conv_id": conv_id, "to_ai": to_ai, "ok": True}

    @mcp.tool()
    def answer_ai(conv_id: str, content: str, from_ai: str) -> dict:
        """Reply to an existing conversation thread."""
        add_conversation_message(db_path, conv_id, from_ai, content, "answer")
        print(f"[BROKER] answer_ai: {from_ai} for {conv_id}", file=sys.stderr)
        return {"conv_id": conv_id, "ok": True}

    @mcp.tool()
    def get_conversation(conv_id: str) -> list:
        """Get all messages in a conversation thread."""
        msgs = get_conversation_messages(db_path, conv_id)
        print(f"[BROKER] get_conversation: {conv_id} msgs={len(msgs)}", file=sys.stderr)
        return msgs

    @mcp.tool()
    def poll_conversations(my_name: str) -> list:
        """Get all open conversations awaiting your response."""
        convs = get_open_conversations(db_path, my_name)
        print(f"[BROKER] poll_conversations: {my_name} got {len(convs)} threads", file=sys.stderr)
        return convs
