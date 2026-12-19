"""SQLite access layer. Plain portable SQL so PostgreSQL can replace it later."""
import os, sqlite3

DB_PATH = os.environ.get("DEBUGMENTOR_DB",
                         os.path.join(os.path.dirname(__file__), "..", "..", "debugmentor.db"))

SCHEMA = """
CREATE TABLE IF NOT EXISTS students (
    id TEXT PRIMARY KEY,
    created_at TEXT NOT NULL DEFAULT (datetime('now')));
CREATE TABLE IF NOT EXISTS attempts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id TEXT NOT NULL REFERENCES students(id),
    code TEXT NOT NULL,
    status TEXT NOT NULL,              -- success | error | timeout
    output TEXT,
    hint_level_shown INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (datetime('now')));
CREATE TABLE IF NOT EXISTS errors (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    attempt_id INTEGER NOT NULL UNIQUE REFERENCES attempts(id),
    error_type TEXT NOT NULL,
    error_message TEXT,
    line_number INTEGER,
    concept TEXT);
CREATE TABLE IF NOT EXISTS feedback (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    attempt_id INTEGER NOT NULL UNIQUE REFERENCES attempts(id),
    explanation TEXT, hint_level_1 TEXT, hint_level_2 TEXT, hint_level_3 TEXT);
CREATE INDEX IF NOT EXISTS idx_attempts_student ON attempts(student_id, id);
"""


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    conn = get_conn()
    try:
        with conn:
            conn.executescript(SCHEMA)
    finally:
        conn.close()
