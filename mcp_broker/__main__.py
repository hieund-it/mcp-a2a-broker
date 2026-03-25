import argparse
import os
import uvicorn
from mcp_broker.server import get_app
from mcp_broker import config


def main():
    parser = argparse.ArgumentParser(description="mcp-a2a-broker - A2A MCP SSE server")
    sub = parser.add_subparsers(dest="cmd")

    serve = sub.add_parser("serve", help="Start SSE server")
    serve.add_argument("--port", type=int, default=config.PORT)
    serve.add_argument("--host", default=config.HOST)
    serve.add_argument("--db", default=config.DB_PATH)

    status = sub.add_parser("status", help="Show broker DB stats")
    status.add_argument("--db", default=config.DB_PATH)

    args = parser.parse_args()

    if args.cmd == "status":
        _status(args)
    else:
        _serve(args)


def _serve(args):
    # Read API key from env (set before process start, e.g. via BROKER_API_KEY)
    api_key = os.getenv("BROKER_API_KEY", "") or None
    auth_note = " | auth: enabled" if api_key else ""
    print(f"[mcp-a2a-broker] SSE server on {args.host}:{args.port} | DB: {args.db}{auth_note}")

    # get_app() passes db_path explicitly so CLI --db arg is respected (not baked config)
    app = get_app(db_path=args.db, api_key=api_key)
    uvicorn.run(app, host=args.host, port=args.port)


def _status(args):
    print(f"[mcp-a2a-broker] Status for DB: {args.db}")
    from mcp_broker.db import get_pending_tasks, list_skills
    try:
        pending = get_pending_tasks(args.db)
        skills = list_skills(args.db)
        print(f" - Pending tasks: {len(pending)}")
        print(f" - Registered skills: {len(skills)}")
    except Exception as e:
        print(f"Error reading DB: {e}")


if __name__ == "__main__":
    main()
