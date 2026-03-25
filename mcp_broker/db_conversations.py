import sqlite3
import os
from datetime import datetime
from mcp_broker.db import get_connection

def init_db_conversations(db_path):
    with get_connection(db_path) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS conversations (
                id TEXT PRIMARY KEY,
                topic TEXT,
                status TEXT NOT NULL DEFAULT "open",
                created_by TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS conversation_messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                conv_id TEXT NOT NULL REFERENCES conversations(id),
                from_ai TEXT NOT NULL,
                content TEXT NOT NULL,
                msg_type TEXT NOT NULL DEFAULT "message",
                created_at TEXT NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS reviews (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                task_id TEXT NOT NULL,
                reviewer_ai TEXT NOT NULL,
                verdict TEXT NOT NULL,
                feedback TEXT,
                created_at TEXT NOT NULL
            )
        """)
        conn.commit()

def create_conversation(db_path, conv_id, topic, created_by):
    now = datetime.now().isoformat()
    with get_connection(db_path) as conn:
        conn.execute(
            "INSERT INTO conversations (id, topic, created_by, created_at) VALUES (?, ?, ?, ?)",
            (conv_id, topic, created_by, now)
        )
        return conv_id

def add_conversation_message(db_path, conv_id, from_ai, content, msg_type="message"):
    now = datetime.now().isoformat()
    with get_connection(db_path) as conn:
        cur = conn.execute(
            "INSERT INTO conversation_messages (conv_id, from_ai, content, msg_type, created_at) VALUES (?, ?, ?, ?, ?)",
            (conv_id, from_ai, content, msg_type, now)
        )
        return cur.lastrowid

def get_conversation_messages(db_path, conv_id):
    with get_connection(db_path) as conn:
        rows = conn.execute(
            "SELECT * FROM conversation_messages WHERE conv_id = ? ORDER BY created_at ASC",
            (conv_id,)
        ).fetchall()
        return [dict(row) for row in rows]

def get_open_conversations(db_path, to_ai):
    with get_connection(db_path) as conn:
        rows = conn.execute("""
            SELECT c.* FROM conversations c
            JOIN conversation_messages m ON c.id = m.conv_id
            WHERE c.status = "open"
            AND m.id = (SELECT MAX(id) FROM conversation_messages WHERE conv_id = c.id)
            AND m.from_ai != ?
        """, (to_ai,)).fetchall()
        return [dict(row) for row in rows]

def insert_review(db_path, task_id, reviewer_ai, verdict, feedback):
    now = datetime.now().isoformat()
    with get_connection(db_path) as conn:
        cur = conn.execute(
            "INSERT INTO reviews (task_id, reviewer_ai, verdict, feedback, created_at) VALUES (?, ?, ?, ?, ?)",
            (task_id, reviewer_ai, verdict, feedback, now)
        )
        return cur.lastrowid

def get_reviews(db_path, task_id):
    with get_connection(db_path) as conn:
        rows = conn.execute(
            "SELECT * FROM reviews WHERE task_id = ? ORDER BY created_at ASC",
            (task_id,)
        ).fetchall()
        return [dict(row) for row in rows]

