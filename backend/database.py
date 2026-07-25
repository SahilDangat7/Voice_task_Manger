import sqlite3
import os

DB_PATH = os.environ.get("DB_PATH", os.path.join(os.path.dirname(__file__), "jarvis.db"))

def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS tasks (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            title           TEXT    NOT NULL,
            datetime        TEXT,
            completed       INTEGER DEFAULT 0,
            priority        TEXT    DEFAULT 'medium',
            recurrence      TEXT    DEFAULT NULL,
            recurrence_end  TEXT    DEFAULT NULL,
            created_at      TEXT    DEFAULT (datetime('now'))
        )
    """)

    _add_column_if_missing(cursor, "tasks", "priority",        "TEXT DEFAULT 'medium'")
    _add_column_if_missing(cursor, "tasks", "recurrence",      "TEXT DEFAULT NULL")
    _add_column_if_missing(cursor, "tasks", "recurrence_end",  "TEXT DEFAULT NULL")

    conn.commit()
    conn.close()


def _add_column_if_missing(cursor, table: str, column: str, definition: str):
    cursor.execute(f"PRAGMA table_info({table})")
    cols = [row[1] for row in cursor.fetchall()]
    if column not in cols:
        cursor.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")