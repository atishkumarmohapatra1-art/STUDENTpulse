"""SQLite persistence layer. User handles are stored only as hashes."""
import hashlib
import sqlite3
from pathlib import Path
from datetime import datetime, timezone

DB_PATH = Path(__file__).resolve().parents[1] / "data" / "studentpulse.db"

def get_connection(db_path=None):
    path = Path(db_path) if db_path else DB_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("""
        CREATE TABLE IF NOT EXISTS posts (
            post_id TEXT PRIMARY KEY,
            author_hash TEXT,
            text TEXT NOT NULL,
            created_at TEXT,
            collected_at TEXT NOT NULL,
            score REAL NOT NULL,
            sentiment TEXT NOT NULL,
            topic TEXT NOT NULL,
            source TEXT NOT NULL
        )
    """)
    conn.execute("CREATE INDEX IF NOT EXISTS idx_posts_created ON posts(created_at)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_posts_sentiment ON posts(sentiment)")
    conn.commit()
    return conn

def hash_author(author_id):
    if not author_id:
        return None
    return hashlib.sha256(str(author_id).encode("utf-8")).hexdigest()[:12]

def save_post(conn, post_id, author_id, text, created_at, score, sentiment, topic, source="X API"):
    collected_at = datetime.now(timezone.utc).isoformat()
    cur = conn.execute("""
        INSERT OR IGNORE INTO posts
        (post_id, author_hash, text, created_at, collected_at, score, sentiment, topic, source)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (str(post_id), hash_author(author_id), str(text), str(created_at or collected_at),
          collected_at, float(score), sentiment, topic, source))
    conn.commit()
    return cur.rowcount == 1

def save_many(conn, records):
    inserted = 0
    for item in records:
        inserted += int(save_post(
            conn, item["post_id"], item.get("author_id"), item["text"],
            item.get("created_at"), item["score"], item["sentiment"],
            item["topic"], item.get("source", "Sample CSV")
        ))
    return inserted

def fetch_posts(conn, limit=5000):
    return conn.execute(
        "SELECT post_id, text, created_at, score, sentiment, topic, source "
        "FROM posts ORDER BY created_at DESC LIMIT ?", (int(limit),)
    ).fetchall()

def clear_posts(conn):
    conn.execute("DELETE FROM posts")
    conn.commit()
