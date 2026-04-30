"""Database setup and initialization for 晋宜斋联络系统"""
from __future__ import annotations
import aiosqlite
from app.config import DB_PATH

# Connection pool - we use a single connection approach with async context
_db: aiosqlite.Connection | None = None

CREATE_TABLES_SQL = """
CREATE TABLE IF NOT EXISTS contacts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT NOT NULL,
    org_name TEXT DEFAULT '',
    phone TEXT DEFAULT '',
    type TEXT DEFAULT 'general',
    source TEXT DEFAULT 'web',
    urgency TEXT DEFAULT 'normal',
    message TEXT DEFAULT '',
    attachments TEXT DEFAULT '[]',  -- JSON array of file paths
    tags TEXT DEFAULT '[]',         -- JSON array of tag strings
    status TEXT DEFAULT 'new',      -- new, contacted, in_progress, resolved, archived
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_contacts_status ON contacts(status);
CREATE INDEX IF NOT EXISTS idx_contacts_type ON contacts(type);
CREATE INDEX IF NOT EXISTS idx_contacts_created ON contacts(created_at);
CREATE INDEX IF NOT EXISTS idx_contacts_urgency ON contacts(urgency);
"""


async def get_db() -> aiosqlite.Connection:
    """Get or create database connection."""
    global _db
    if _db is None or _db._conn is None:
        _db = await aiosqlite.connect(str(DB_PATH))
        await _db.execute("PRAGMA journal_mode=WAL")
        await _db.execute("PRAGMA foreign_keys=ON")
        await _db.commit()
    return _db


async def init_db():
    """Initialize database tables."""
    db = await get_db()
    await db.executescript(CREATE_TABLES_SQL)
    await db.commit()
    print(f"[DB] Initialized: {DB_PATH}")


async def close_db():
    """Close database connection."""
    global _db
    if _db:
        await _db.close()
        _db = None
        print("[DB] Connection closed")
