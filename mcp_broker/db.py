import sqlite3
import json
import os
import logging
from datetime import datetime, timedelta

def get_connection(db_path):
    dirname = os.path.dirname(db_path)
    if dirname:
        os.makedirs(dirname, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA synchronous=NORMAL")
    return conn

def init_db(db_path):
    with get_connection(db_path) as conn:
        # messages table
        conn.execute("""
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                from_ai TEXT NOT NULL,
                to_ai TEXT NOT NULL,
                content TEXT NOT NULL,
                read INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL
            )
        """)
        # broker_tasks table
        conn.execute("""
            CREATE TABLE IF NOT EXISTS broker_tasks (
                id TEXT PRIMARY KEY,
                status TEXT NOT NULL,
                prompt TEXT NOT NULL,
                context TEXT,
                owner TEXT,
                result TEXT,
                claimed_at TEXT,
                checkpoint_written INTEGER DEFAULT 0,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
        """)
        # shared_context table
        conn.execute("""
            CREATE TABLE IF NOT EXISTS shared_context (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
        """)
        # skill_catalog table
        conn.execute("""
            CREATE TABLE IF NOT EXISTS skill_catalog (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ai_name TEXT NOT NULL,
                skill_name TEXT NOT NULL,
                description TEXT NOT NULL,
                keywords TEXT,
                params TEXT,
                registered_at TEXT NOT NULL,
                UNIQUE(ai_name, skill_name)
            )
        """)
        conn.commit()

def insert_message(db_path, from_ai, to_ai, content):
    now = datetime.now().isoformat()
    with get_connection(db_path) as conn:
        cur = conn.execute(
            "INSERT INTO messages (from_ai, to_ai, content, created_at) VALUES (?, ?, ?, ?)",
            (from_ai, to_ai, content, now)
        )
        return cur.lastrowid

def get_messages(db_path, to_ai, unread_only=True):
    query = "SELECT * FROM messages WHERE to_ai = ?"
    params = [to_ai]
    if unread_only:
        query += " AND read = 0"
    query += " ORDER BY created_at ASC"
    with get_connection(db_path) as conn:
        rows = conn.execute(query, params).fetchall()
        return [dict(row) for row in rows]

def mark_read(db_path, message_ids):
    if not message_ids:
        return
    placeholders = ",".join(["?"] * len(message_ids))
    with get_connection(db_path) as conn:
        conn.execute(f"UPDATE messages SET read = 1 WHERE id IN ({placeholders})", message_ids)

def insert_task(db_path, task_dict):
    now = datetime.now().isoformat()
    with get_connection(db_path) as conn:
        conn.execute(
            """INSERT INTO broker_tasks (id, status, prompt, context, owner, result, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                task_dict["id"],
                task_dict.get("status", "pending"),
                task_dict["prompt"],
                json.dumps(task_dict.get("context", [])),
                task_dict.get("owner"),
                task_dict.get("result"),
                task_dict.get("created_at", now),
                task_dict.get("updated_at", now)
            )
        )

def update_task(db_path, task_id, **fields):
    if not fields:
        return
    fields["updated_at"] = datetime.now().isoformat()

    # Claiming logic
    if fields.get("status") == "executing" and not fields.get("claimed_at"):
        fields["claimed_at"] = fields["updated_at"]

    allowed_columns = {"status", "prompt", "context", "owner", "result", "claimed_at", "checkpoint_written", "updated_at"}
    set_clauses = []
    params = []
    for k, v in fields.items():
        if k in allowed_columns:
            set_clauses.append(k + " = ?")
            if k == "context" and isinstance(v, (list, dict)):
                params.append(json.dumps(v))
            else:
                params.append(v)

    params.append(task_id)
    with get_connection(db_path) as conn:
        sql = "UPDATE broker_tasks SET " + ", ".join(set_clauses) + " WHERE id = ?"
        conn.execute(sql, params)

def get_task(db_path, task_id):
    with get_connection(db_path) as conn:
        row = conn.execute("SELECT * FROM broker_tasks WHERE id = ?", (task_id,)).fetchone()
        if row:
            d = dict(row)
            if d.get("context"):
                try: d["context"] = json.loads(d["context"])
                except: pass
            return d
    return None

def get_pending_tasks(db_path):
    return get_tasks_by_status(db_path, "pending")

def get_tasks_by_status(db_path, status):
    with get_connection(db_path) as conn:
        rows = conn.execute("SELECT * FROM broker_tasks WHERE status = ? ORDER BY created_at ASC", (status,)).fetchall()
        results = []
        for row in rows:
            d = dict(row)
            if d.get("context"):
                try: d["context"] = json.loads(d["context"])
                except: pass
            results.append(d)
        return results

def claim_task_atomic(db_path: str, owner: str) -> dict | None:
    """Atomically claim next pending task.

    Uses BEGIN IMMEDIATE to acquire the write lock before SELECT+UPDATE,
    preventing race conditions when multiple agents poll concurrently.
    """
    now = datetime.now().isoformat()
    # Use a raw connection (not the context-manager helper) for manual transaction control
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    try:
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute(
            "SELECT * FROM broker_tasks WHERE status = 'pending' ORDER BY created_at ASC LIMIT 1"
        ).fetchone()
        if not row:
            conn.execute("ROLLBACK")
            return None
        task = dict(row)
        conn.execute(
            "UPDATE broker_tasks SET status='executing', owner=?, claimed_at=?, updated_at=? WHERE id=?",
            (owner, now, now, task["id"]),
        )
        conn.execute("COMMIT")
        # Deserialize JSON context field
        if task.get("context"):
            try:
                task["context"] = json.loads(task["context"])
            except (json.JSONDecodeError, ValueError):
                logging.warning("claim_task_atomic: could not parse context for task %s", task["id"])
        task.update({"status": "executing", "owner": owner, "claimed_at": now, "updated_at": now})
        return task
    except Exception:
        try:
            conn.execute("ROLLBACK")
        except Exception:
            pass
        raise
    finally:
        conn.close()


def recover_stale_tasks(db_path, timeout_minutes=10):
    now = datetime.now()
    threshold = (now - timedelta(minutes=timeout_minutes)).isoformat()
    with get_connection(db_path) as conn:
        cur = conn.execute(
            "UPDATE broker_tasks SET status = \"pending\", owner = NULL, claimed_at = NULL WHERE status = \"executing\" AND claimed_at < ?",
            (threshold,)
        )
        return cur.rowcount

def set_context(db_path, key, value):
    now = datetime.now().isoformat()
    with get_connection(db_path) as conn:
        conn.execute(
            "INSERT INTO shared_context (key, value, updated_at) VALUES (?, ?, ?) ON CONFLICT(key) DO UPDATE SET value=excluded.value, updated_at=excluded.updated_at",
            (key, value, now)
        )

def get_context(db_path, key):
    with get_connection(db_path) as conn:
        row = conn.execute("SELECT value FROM shared_context WHERE key = ?", (key,)).fetchone()
        return row["value"] if row else None

def register_skill(db_path, ai_name, skill_name, description, keywords=None):
    now = datetime.now().isoformat()
    kw_json = json.dumps(keywords if keywords else [])
    with get_connection(db_path) as conn:
        conn.execute(
            """INSERT INTO skill_catalog (ai_name, skill_name, description, keywords, registered_at)
               VALUES (?, ?, ?, ?, ?)
               ON CONFLICT(ai_name, skill_name) DO UPDATE SET
               description=excluded.description, keywords=excluded.keywords, registered_at=excluded.registered_at""",
            (ai_name, skill_name, description, kw_json, now)
        )

def list_skills(db_path, ai_name=None):
    query = "SELECT * FROM skill_catalog"
    params = []
    if ai_name:
        query += " WHERE ai_name = ?"
        params.append(ai_name)
    with get_connection(db_path) as conn:
        rows = conn.execute(query, params).fetchall()
        results = []
        for row in rows:
            d = dict(row)
            if d.get("keywords"):
                try: d["keywords"] = json.loads(d["keywords"])
                except: d["keywords"] = []
            results.append(d)
        return results
