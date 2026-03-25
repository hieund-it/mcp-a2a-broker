import sys
from mcp.server.fastmcp import FastMCP

def register_skill_tools(mcp: FastMCP, db_path: str):
    from mcp_broker.db import register_skill as db_register, list_skills

    @mcp.tool()
    def register_skill(ai_name: str, skill_name: str, description: str, keywords: list[str] = None) -> dict:
        """Register an AI's capability with the broker."""
        db_register(db_path, ai_name, skill_name, description, keywords or [])
        print(f"[BROKER] register_skill: {ai_name}:{skill_name}", file=sys.stderr)
        return {"ok": True}

    @mcp.tool()
    def suggest_skill(query: str) -> list:
        """Find the best AI skill matching the query keywords."""
        all_skills = list_skills(db_path)
        matches = []
        q = query.lower()
        for s in all_skills:
            # Simple keyword match
            match_score = 0
            for k in s.get("keywords", []):
                if k.lower() in q:
                    match_score += 1
            if match_score > 0:
                s["score"] = match_score
                matches.append(s)
        
        matches.sort(key=lambda x: x["score"], reverse=True)
        print(f"[BROKER] suggest_skill: '{query}' found {len(matches)} matches", file=sys.stderr)
        return matches[:3]
