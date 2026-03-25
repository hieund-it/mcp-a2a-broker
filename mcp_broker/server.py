from pathlib import Path
from mcp.server.fastmcp import FastMCP
from mcp_broker import config
from mcp_broker.db import init_db
from mcp_broker.db_conversations import init_db_conversations
from mcp_broker.tools.messaging import register_messaging_tools
from mcp_broker.tools.tasks import register_task_tools
from mcp_broker.tools.context import register_context_tools
from mcp_broker.tools.skills import register_skill_tools
from mcp_broker.tools.conversations import register_conversation_tools
from mcp_broker.tools.reviews import register_review_tools


class _APIKeyGate:
    """Pure ASGI middleware for API key authentication.

    Uses raw ASGI (not BaseHTTPMiddleware) to avoid buffering SSE streams.
    Checks Authorization: Bearer <key> on all requests except /health.
    Only active when api_key is non-empty.
    """

    def __init__(self, app, api_key: str):
        self.app = app
        self.api_key = api_key

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http" and scope.get("path", "") != "/health":
            headers = {k: v for k, v in scope.get("headers", [])}
            auth = headers.get(b"authorization", b"").decode("utf-8", errors="replace")
            if auth != f"Bearer {self.api_key}":
                body = b'{"error": "Unauthorized"}'
                await send({
                    "type": "http.response.start",
                    "status": 401,
                    "headers": [
                        (b"content-type", b"application/json"),
                        (b"content-length", str(len(body)).encode()),
                    ],
                })
                await send({"type": "http.response.body", "body": body})
                return
        await self.app(scope, receive, send)


def create_server(db_path: str | None = None) -> FastMCP:
    """Create and configure the FastMCP SSE server.

    Args:
        db_path: Path to SQLite DB. Defaults to config.DB_PATH (env var BROKER_DB_PATH).
    """
    db_path = db_path or config.DB_PATH
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    init_db(db_path)
    init_db_conversations(db_path)

    mcp = FastMCP("mcp-a2a-broker")
    register_messaging_tools(mcp, db_path)
    register_task_tools(mcp, db_path)
    register_context_tools(mcp, db_path)
    register_skill_tools(mcp, db_path)
    register_conversation_tools(mcp, db_path)
    register_review_tools(mcp, db_path)

    try:
        @mcp.custom_route("/health", methods=["GET"])
        async def health(request):
            from starlette.responses import JSONResponse
            return JSONResponse({"status": "ok", "db": db_path, "port": config.PORT})
    except Exception as e:
        print(f"Warning: Could not register /health endpoint: {e}")

    return mcp


def get_app(db_path: str | None = None, api_key: str | None = None):
    """Build the ASGI app, optionally wrapped with API key auth gate.

    Args:
        db_path: Passed directly to create_server() — CLI args work correctly.
        api_key: If non-empty, wraps sse_app with _APIKeyGate middleware.
    """
    mcp = create_server(db_path=db_path)
    app = mcp.sse_app
    resolved_key = api_key if api_key is not None else config.API_KEY
    if resolved_key:
        app = _APIKeyGate(app, resolved_key)
    return app
