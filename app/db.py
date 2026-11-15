import os
import sqlite3

DB_PATH = os.getenv("DATABASE_PATH", os.getenv("DATABASE_URL", "sqlite:///./miniwiki.db").removeprefix("sqlite:///"))

def connect():
    db = sqlite3.connect(DB_PATH)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys=ON")
    return db

def init_db():
    with connect() as db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, username TEXT UNIQUE NOT NULL, password_hash TEXT NOT NULL, role TEXT NOT NULL CHECK(role IN ('admin','editor','reader')), is_active INTEGER NOT NULL DEFAULT 1);
        CREATE TABLE IF NOT EXISTS pages(id INTEGER PRIMARY KEY, path TEXT UNIQUE NOT NULL, title TEXT NOT NULL, body_md TEXT NOT NULL DEFAULT '', search_text TEXT NOT NULL DEFAULT '', updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
        CREATE TABLE IF NOT EXISTS tags(id INTEGER PRIMARY KEY, slug TEXT UNIQUE NOT NULL, name TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS page_tags(page_id INTEGER REFERENCES pages(id) ON DELETE CASCADE, tag_id INTEGER REFERENCES tags(id) ON DELETE CASCADE, PRIMARY KEY(page_id,tag_id));
        """)
        columns = {row[1] for row in db.execute("PRAGMA table_info(pages)")}
        if "search_text" not in columns:
            db.execute("ALTER TABLE pages ADD COLUMN search_text TEXT NOT NULL DEFAULT ''")
        db.execute("CREATE INDEX IF NOT EXISTS ix_pages_path ON pages(path)")
