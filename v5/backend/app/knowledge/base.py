"""Knowledge Base — persists chat learnings across conversations.

Stores:
- Conversation summaries (what was discussed)
- Key facts extracted from conversations
- Source references (ArXiv papers, URLs)

Agent can search knowledge to answer questions from past chats.
"""

import json
import logging
import sqlite3
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

_local = threading.local()


def _get_db(db_path: str | None = None) -> sqlite3.Connection:
    """Get thread-local DB connection."""
    if not hasattr(_local, "conn") or _local.conn is None:
        path = db_path or Path(__file__).parent.parent.parent / "knowledge.db"
        _local.conn = sqlite3.connect(str(path))
        _local.conn.row_factory = sqlite3.Row
        _init_db(_local.conn)
    return _local.conn


def _init_db(conn: sqlite3.Connection) -> None:
    conn.execute("""
        CREATE TABLE IF NOT EXISTS knowledge (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            topic TEXT NOT NULL,
            content TEXT NOT NULL,
            source TEXT DEFAULT 'chat',
            source_url TEXT,
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            updated_at TEXT NOT NULL DEFAULT (datetime('now'))
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS conversation_summaries (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            conversation_id TEXT NOT NULL,
            title TEXT,
            summary TEXT,
            created_at TEXT NOT NULL DEFAULT (datetime('now'))
        )
    """)
    conn.execute("""
        CREATE INDEX IF NOT EXISTS idx_knowledge_topic ON knowledge(topic)
    """)
    conn.commit()


def store_fact(topic: str, content: str, source: str = "chat", source_url: str | None = None) -> None:
    """Store a fact in the knowledge base."""
    db = _get_db()
    now = datetime.now(timezone.utc).isoformat()
    db.execute(
        "INSERT INTO knowledge (topic, content, source, source_url, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?)",
        (topic, content, source, source_url, now, now),
    )
    db.commit()
    logger.info("Knowledge stored: topic=%s source=%s", topic, source)


def search_knowledge(query: str, limit: int = 5) -> list[dict[str, Any]]:
    """Search knowledge base by topic or content."""
    db = _get_db()
    like = f"%{query}%"
    rows = db.execute(
        "SELECT topic, content, source, source_url, created_at FROM knowledge WHERE topic LIKE ? OR content LIKE ? ORDER BY created_at DESC LIMIT ?",
        (like, like, limit),
    ).fetchall()
    return [dict(r) for r in rows]


def summarize_conversation(conversation_id: str, title: str, summary: str) -> None:
    """Store a conversation summary for later retrieval."""
    db = _get_db()
    now = datetime.now(timezone.utc).isoformat()
    db.execute(
        "INSERT INTO conversation_summaries (conversation_id, title, summary, created_at) VALUES (?, ?, ?, ?)",
        (conversation_id, title, summary, now),
    )
    db.commit()


def search_conversations(query: str, limit: int = 5) -> list[dict[str, Any]]:
    """Search past conversation summaries."""
    db = _get_db()
    like = f"%{query}%"
    rows = db.execute(
        "SELECT conversation_id, title, summary, created_at FROM conversation_summaries WHERE title LIKE ? OR summary LIKE ? ORDER BY created_at DESC LIMIT ?",
        (like, like, limit),
    ).fetchall()
    return [dict(r) for r in rows]


def get_all_topics() -> list[str]:
    """Get all distinct topics in the knowledge base."""
    db = _get_db()
    rows = db.execute("SELECT DISTINCT topic FROM knowledge ORDER BY topic").fetchall()
    return [r["topic"] for r in rows]


def delete_old_knowledge(days: int = 30) -> int:
    """Delete knowledge older than N days. Returns count."""
    db = _get_db()
    from datetime import datetime, timedelta, timezone

    cutoff = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()
    count = db.execute("DELETE FROM knowledge WHERE created_at < ?", (cutoff,)).rowcount
    db.commit()
    return count
