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


def block_number(phone: str, call_id: str | None, reason: str = "asked on call"):
    with connect() as con:
        con.execute(
            "INSERT OR IGNORE INTO do_not_call (phone, reason, call_id, created_at) VALUES (?,?,?,?)",
            [phone, reason, call_id, now()],
        )


def blocked_since(phone: str) -> str | None:
    found = rows("SELECT created_at FROM do_not_call WHERE phone=?", phone)
    return found[0]["created_at"] if found else None


def attempts_since(phone: str, since: datetime) -> int:
    """Real phone calls to a number, whichever lead entry they were made from."""
    return rows(
        "SELECT COUNT(*) AS n FROM calls c JOIN leads l ON l.id = c.lead_id"
        " WHERE l.phone=? AND c.mode IN ('test','live') AND c.started_at >= ?",
        phone,
        since.astimezone(UTC).isoformat(timespec="milliseconds"),
    )[0]["n"]


def lead(lead_id: int) -> dict | None:
    found = rows("SELECT * FROM leads WHERE id=?", lead_id)
    return found[0] if found else None


def update_lead(lead_id: int, **values):
    sets = ", ".join(f"{k}=?" for k in values)
    with connect() as con:
        con.execute(f"UPDATE leads SET {sets} WHERE id=?", [*values.values(), lead_id])


def numbers() -> dict:
    """The figures at the top of the history page."""
    return rows(
        "SELECT COUNT(*) AS calls,"
        " COALESCE(SUM(EXISTS(SELECT 1 FROM transcript_turns t"
        "   WHERE t.call_id=c.id AND t.speaker='user')), 0) AS answered,"
        " COALESCE(SUM(EXISTS(SELECT 1 FROM meetings m"
        "   WHERE m.call_id=c.id AND m.kind='meeting')), 0) AS meetings,"
        " AVG(cost_estimate) AS average_cost FROM calls c WHERE outcome IS NOT NULL"
    )[0]


def rows(sql: str, *args) -> list[dict]:
    with connect() as con:
        return [dict(r) for r in con.execute(sql, args)]


def recent_calls(limit: int = 50) -> list[dict]:
    return rows(
        "SELECT c.id, c.mode, c.role, c.setup, c.started_at, c.duration, c.outcome,"
        " l.name AS lead_name FROM calls c LEFT JOIN leads l ON l.id = c.lead_id"
        " ORDER BY c.started_at DESC LIMIT ?",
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
