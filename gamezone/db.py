"""SQLite storage."""
from __future__ import annotations

import sqlite3
from datetime import datetime
from pathlib import Path

from .logic import Session

SCHEMA = """
CREATE TABLE IF NOT EXISTS readings (console TEXT, ts TEXT, watts REAL);
CREATE INDEX IF NOT EXISTS ix_readings ON readings(console, ts);
CREATE TABLE IF NOT EXISTS sessions (
  id INTEGER PRIMARY KEY, console TEXT, start TEXT, end TEXT, staff TEXT, amount REAL, game TEXT
);
"""


class DB:
    def __init__(self, path: str | Path = "gamezone.db"):
        self.conn = sqlite3.connect(path, check_same_thread=False)
        self.conn.executescript(SCHEMA)

    def add_reading(self, console: str, ts: datetime, watts: float) -> None:
        self.conn.execute("INSERT INTO readings VALUES (?,?,?)", (console, ts.isoformat(timespec="seconds"), watts))
        self.conn.commit()

    def add_readings(self, rows: list[tuple[str, datetime, float]]) -> None:
        self.conn.executemany("INSERT INTO readings VALUES (?,?,?)",
                              [(c, t.isoformat(timespec="seconds"), w) for c, t, w in rows])
        self.conn.commit()

    def readings(self, console: str, since: datetime, until: datetime) -> list[tuple[datetime, float]]:
        rows = self.conn.execute(
            "SELECT ts, watts FROM readings WHERE console=? AND ts>=? AND ts<? ORDER BY ts",
            (console, since.isoformat(timespec="seconds"), until.isoformat(timespec="seconds")))
        return [(datetime.fromisoformat(t), w) for t, w in rows]

    def consoles(self) -> list[str]:
        return [r[0] for r in self.conn.execute("SELECT DISTINCT console FROM readings ORDER BY console")]

    def start_session(self, console: str, ts: datetime, staff: str, game: str = "") -> int:
        cur = self.conn.execute("INSERT INTO sessions VALUES (NULL,?,?,NULL,?,0,?)",
                                (console, ts.isoformat(timespec="seconds"), staff, game))
        self.conn.commit()
        return cur.lastrowid

    def end_session(self, session_id: int, ts: datetime, amount: float) -> None:
        self.conn.execute("UPDATE sessions SET end=?, amount=? WHERE id=?",
                          (ts.isoformat(timespec="seconds"), amount, session_id))
        self.conn.commit()

    def sessions(self, console: str, since: datetime, until: datetime) -> list[Session]:
        rows = self.conn.execute(
            "SELECT start, end, staff, amount FROM sessions WHERE console=? AND start<? AND (end IS NULL OR end>=?)",
            (console, until.isoformat(timespec="seconds"), since.isoformat(timespec="seconds")))
        return [Session(console, datetime.fromisoformat(s), datetime.fromisoformat(e) if e else None, st, a)
                for s, e, st, a in rows]
