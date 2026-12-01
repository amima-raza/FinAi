"""
db.py - database connection helpers (SQLite).

SQLite is a single file on disk (instance/finai.db). No server is needed,
which keeps the app light enough for a 4 GB RAM laptop.
"""
import os
import sqlite3

from flask import current_app, g


def get_db():
    """Return one SQLite connection per web request (stored on flask.g)."""
    if "db" not in g:
        g.db = connect(current_app.config["DATABASE"])
    return g.db


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row          # rows behave like dictionaries
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def close_db(_exc=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_schema(conn):
    schema_path = os.path.join(os.path.dirname(__file__), "schema.sql")
    with open(schema_path, encoding="utf-8") as f:
        conn.executescript(f.read())
    migrate(conn)
    conn.commit()


SAMPLE_TABLES = ("transactions", "invoices", "receipts", "reserve_transfers", "budgets")


def migrate(conn):
    """Bring a database created by an older version up to date without losing data."""
    for table in SAMPLE_TABLES:
        columns = [r[1] for r in conn.execute(f"PRAGMA table_info({table})")]
        if "is_sample" not in columns:
            conn.execute(f"ALTER TABLE {table} ADD COLUMN is_sample INTEGER NOT NULL DEFAULT 0")


def init_app(app):
    app.teardown_appcontext(close_db)
    os.makedirs(os.path.dirname(app.config["DATABASE"]), exist_ok=True)
    conn = connect(app.config["DATABASE"])
    init_schema(conn)
    conn.close()
