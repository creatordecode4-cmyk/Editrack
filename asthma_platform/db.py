"""SQLite connection and schema. The schema is plain SQL in sql/schema.sql."""

import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from asthma_platform import config


def utc_now() -> str:
    """Current time as a UTC ISO-8601 string, to the second."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def connect(db_path: Path = config.DB_PATH) -> sqlite3.Connection:
    """Open the database, creating the file and the schema if needed."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript(config.SCHEMA_PATH.read_text(encoding="utf-8"))
    return conn
