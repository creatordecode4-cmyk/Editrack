"""SQLite storage. Every function opens its own short transaction."""

import json
import sqlite3
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta

from .settings import DATA

SCHEMA = """
CREATE TABLE IF NOT EXISTS leads (
  id INTEGER PRIMARY KEY, name TEXT, business TEXT, phone TEXT, service_interest TEXT, notes TEXT,
  consent_type TEXT, consent_source TEXT, consent_at TEXT, consent_proof TEXT,
  consent_register_ref TEXT, consent_withdrawn_at TEXT,
  dnd_checked_at TEXT, status TEXT DEFAULT 'new', created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS calls (
  id TEXT PRIMARY KEY, lead_id INTEGER REFERENCES leads(id),
  mode TEXT NOT NULL CHECK (mode IN ('practice','test','live')),
  role TEXT NOT NULL DEFAULT 'agent', setup TEXT, voice TEXT,
  started_at TEXT NOT NULL, duration REAL, outcome TEXT, summary TEXT, next_action TEXT,
  review TEXT, recording_path TEXT, cost_estimate REAL
);
CREATE TABLE IF NOT EXISTS transcript_turns (
  id INTEGER PRIMARY KEY, call_id TEXT NOT NULL REFERENCES calls(id),
  speaker TEXT NOT NULL, text TEXT NOT NULL, timestamp TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS turn_timings (
  id INTEGER PRIMARY KEY, call_id TEXT NOT NULL REFERENCES calls(id),
  stt_ms INTEGER, llm_ms INTEGER, tts_ms INTEGER, total_ms INTEGER, timestamp TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS meetings (
  id INTEGER PRIMARY KEY, call_id TEXT REFERENCES calls(id), kind TEXT NOT NULL,
  at TEXT NOT NULL, topic TEXT, created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS deal_drafts (
  id INTEGER PRIMARY KEY, call_id TEXT REFERENCES calls(id),
  service TEXT, scope TEXT, budget TEXT, notes TEXT, created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS do_not_call (
  phone TEXT PRIMARY KEY, reason TEXT, call_id TEXT, created_at TEXT NOT NULL
);
"""


def now() -> str:
    return datetime.now(UTC).isoformat(timespec="milliseconds")


@contextmanager
def connect():
    DATA.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(DATA / "calls.db", timeout=5)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys=ON")
    try:
        with con:
            yield con
    finally:
        con.close()


def init():
    with connect() as con:
        con.execute("PRAGMA journal_mode=WAL")
        con.executescript(SCHEMA)
        # A crash or a closed terminal leaves calls without an outcome.
        con.execute("UPDATE calls SET outcome='failed' WHERE outcome IS NULL")


def insert(table: str, **values) -> int:
    """Table and column names always come from our own code, never from a request."""
    cols = ", ".join(values)
    marks = ", ".join("?" * len(values))
    with connect() as con:
        cur = con.execute(f"INSERT INTO {table} ({cols}) VALUES ({marks})", list(values.values()))
        return cur.lastrowid


def update_call(call_id: str, **values):
    sets = ", ".join(f"{k}=?" for k in values)
    with connect() as con:
        con.execute(f"UPDATE calls SET {sets} WHERE id=?", [*values.values(), call_id])


def add_turn(call_id: str, speaker: str, text: str):
    insert("transcript_turns", call_id=call_id, speaker=speaker, text=text, timestamp=now())


def block_number(phone: str, call_id: str, reason: str = "asked on call"):
    with connect() as con:
        con.execute(
            "INSERT OR IGNORE INTO do_not_call (phone, reason, call_id, created_at) VALUES (?,?,?,?)",
            [phone, reason, call_id, now()],
        )


def rows(sql: str, *args) -> list[dict]:
    with connect() as con:
        return [dict(r) for r in con.execute(sql, args)]


def recent_calls(limit: int = 50) -> list[dict]:
    return rows(
        "SELECT id, mode, role, setup, started_at, duration, outcome, summary FROM calls"
        " ORDER BY started_at DESC LIMIT ?",
        limit,
    )


def call_detail(call_id: str) -> dict | None:
    found = rows("SELECT * FROM calls WHERE id=?", call_id)
    if not found:
        return None
    call = found[0]
    call["review"] = json.loads(call["review"]) if call["review"] else None
    call["has_recording"] = bool(call.pop("recording_path"))
    for key, table in (
        ("turns", "transcript_turns"),
        ("timings", "turn_timings"),
        ("meetings", "meetings"),
        ("deals", "deal_drafts"),
    ):
        call[key] = rows(f"SELECT * FROM {table} WHERE call_id=? ORDER BY id", call_id)
    return call


def delete_old_recordings(days: int) -> int:
    cutoff = (datetime.now(UTC) - timedelta(days=days)).isoformat(timespec="milliseconds")
    old = rows(
        "SELECT id, recording_path FROM calls WHERE recording_path IS NOT NULL AND started_at < ?",
        cutoff,
    )
    for call in old:
        (DATA / call["recording_path"]).unlink(missing_ok=True)
        update_call(call["id"], recording_path=None)
    return len(old)
