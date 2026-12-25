import os
import sqlite3
from pathlib import Path


DEFAULT_DB = Path(__file__).resolve().parents[1] / "ticketrouter.db"

# UTC time as text, in the same format SQLite uses
PG_NOW = "to_char(now() AT TIME ZONE 'utc', 'YYYY-MM-DD HH24:MI:SS')"

# SQLite wording used in main.py -> PostgreSQL wording
PG_REPLACEMENTS = [
    ("DATE('now', '-6 days')",
     "to_char((now() AT TIME ZONE 'utc')::date - 6, 'YYYY-MM-DD')"),
    ("DATE(created_at)", "substr(created_at, 1, 10)"),
    ("julianday(resolved_at)",
     "(extract(epoch FROM resolved_at::timestamp)::float8 / 86400)"),
    ("julianday(created_at)",
     "(extract(epoch FROM created_at::timestamp)::float8 / 86400)"),
    ("CURRENT_TIMESTAMP", PG_NOW),
    ("INTEGER PRIMARY KEY AUTOINCREMENT", "SERIAL PRIMARY KEY"),
    (" REAL", " DOUBLE PRECISION"),
    ("?", "%s"),
]


class PostgresCursor:
    def __init__(self, cursor, lastrowid=None):
        self.cursor = cursor
        self.lastrowid = lastrowid

    def fetchone(self):
        return self.cursor.fetchone()

    def fetchall(self):
        return self.cursor.fetchall()


class PostgresConnection:
    def __init__(self, url):
        import psycopg
        from psycopg.rows import dict_row

        self.connection = psycopg.connect(url, row_factory=dict_row)

    def execute(self, query, params=()):
        for old, new in PG_REPLACEMENTS:
            query = query.replace(old, new)

        is_insert = query.lstrip().upper().startswith("INSERT")
        if is_insert:
            query += " RETURNING id"

        cursor = self.connection.execute(query, tuple(params) or None)
        lastrowid = cursor.fetchone()["id"] if is_insert else None

        return PostgresCursor(cursor, lastrowid)

    def commit(self):
        self.connection.commit()

    def __enter__(self):
        return self

    def __exit__(self, error_type, error, traceback):
        if error_type:
            self.connection.rollback()
        else:
            self.connection.commit()
        self.connection.close()


def get_connection():
    url = os.getenv("DATABASE_URL")
    if url:
        return PostgresConnection(url)

    db_path = os.getenv("TICKETROUTER_DB", str(DEFAULT_DB))

    connection = sqlite3.connect(db_path)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")

    return connection
def init_db():
    with get_connection() as connection:

        connection.execute("""
            CREATE TABLE IF NOT EXISTS tickets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ticket_number TEXT UNIQUE,
                subject TEXT NOT NULL,
                description TEXT NOT NULL,
                customer_name TEXT NOT NULL,
                customer_email TEXT NOT NULL,
                priority TEXT NOT NULL DEFAULT 'Medium',
                status TEXT NOT NULL DEFAULT 'Open',

                predicted_queue TEXT,
                confidence REAL,
                top_predictions TEXT,

                assigned_queue TEXT,
                assigned_agent TEXT,

                needs_review INTEGER NOT NULL DEFAULT 0,

                model_version TEXT,
                inference_latency_ms REAL,

                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                resolved_at TEXT
            )
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_tickets_status
            ON tickets(status)
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_tickets_queue
            ON tickets(assigned_queue)
        """)

        connection.commit()
