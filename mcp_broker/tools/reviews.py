import sys
from mcp.server.fastmcp import FastMCP

def register_review_tools(mcp: FastMCP, db_path: str):
    from mcp_broker.db_conversations import insert_review, get_reviews

    @mcp.tool()
    def request_peer_review(task_id: str, reviewer_ai: str, proposer_ai: str) -> dict:
        """Request a peer review from another AI agent."""
        # This basically sends a message to the reviewer asking them to review the task
        from mcp_broker.db import insert_message
        msg = f"PEER REVIEW REQUEST for task {task_id}. Please review my changes and submit a verdict."
        msg_id = insert_message(db_path, proposer_ai, reviewer_ai, msg)
        print(f"[BROKER] request_peer_review: {task_id} to {reviewer_ai}", file=sys.stderr)
        return {"task_id": task_id, "reviewer_ai": reviewer_ai, "message_id": msg_id, "ok": True}

    @mcp.tool()
    def submit_review(task_id: str, reviewer_ai: str, verdict: str, feedback: str = None) -> dict:
        """Submit a review verdict (approved/rejected) and feedback."""
        rid = insert_review(db_path, task_id, reviewer_ai, verdict, feedback)
        print(f"[BROKER] submit_review: {task_id} by {reviewer_ai} verdict={verdict}", file=sys.stderr)
        return {"review_id": rid, "ok": True}

    @mcp.tool()
    def get_combined_review(task_id: str) -> dict:
        """Get all reviews for a specific task."""
        reviews = get_reviews(db_path, task_id)
        # Simple combined logic: all must be approved
        all_approved = len(reviews) > 0 and all(r["verdict"].lower() in ["approved", "pass"] for r in reviews)
        print(f"[BROKER] get_combined_review: {task_id} reviews={len(reviews)} approved={all_approved}", file=sys.stderr)
        return {"task_id": task_id, "all_approved": all_approved, "reviews": reviews}
