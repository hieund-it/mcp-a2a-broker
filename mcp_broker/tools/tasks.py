import sys
from mcp.server.fastmcp import FastMCP

def register_task_tools(mcp: FastMCP, db_path: str):
    from mcp_broker.db import insert_task, update_task, claim_task_atomic

    @mcp.tool()
    def post_task(id: str, prompt: str, context: list[str] = None) -> dict:
        """Add a task to the broker queue."""
        insert_task(db_path, {"id": id, "prompt": prompt, "context": context or []})
        print(f"[BROKER] post_task: {id}", file=sys.stderr)
        return {"id": id, "ok": True}

    @mcp.tool()
    def claim_next_task(owner: str) -> dict:
        """Atomically claim the next pending task for this AI. Safe for concurrent agents."""
        task = claim_task_atomic(db_path, owner)
        if task is None:
            return {"task": None}
        print(f"[BROKER] claim_task: {task['id']} by {owner}", file=sys.stderr)
        return {"task": task}

    @mcp.tool()
    def complete_task(id: str, result: str, status: str = "done") -> dict:
        """Mark a task as done or failed with result content."""
        update_task(db_path, id, status=status, result=result)
        print(f"[BROKER] complete_task: {id} status={status}", file=sys.stderr)
        return {"id": id, "ok": True}
