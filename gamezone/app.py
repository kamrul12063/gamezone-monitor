"""FastAPI backend + dashboard.

    uvicorn gamezone.app:app --reload        # then open http://127.0.0.1:8000
"""
from __future__ import annotations

import os
from datetime import datetime, timedelta
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel

from .db import DB
from .logic import alerts, play_minutes, state_from_watts, unbilled_minutes

RATE_PER_HOUR = float(os.environ.get("RATE_PER_HOUR", "120"))   # BDT, set your own
DEVICE_KEY = os.environ.get("DEVICE_KEY", "demo-key")

app = FastAPI(title="Game Zone Monitor")
db = DB(os.environ.get("GAMEZONE_DB", "gamezone.db"))


class Reading(BaseModel):
    console: str
    watts: float
    key: str
    ts: datetime | None = None


class SessionStart(BaseModel):
    console: str
    staff: str
    game: str = ""


class SessionEnd(BaseModel):
    session_id: int
    amount: float


def _now() -> datetime:
    return datetime.now().replace(microsecond=0)


@app.post("/api/readings")
def add_reading(r: Reading):
    if r.key != DEVICE_KEY:
        raise HTTPException(401, "bad device key")
    db.add_reading(r.console, r.ts or _now(), r.watts)
    return {"state": state_from_watts(r.watts)}


@app.post("/api/sessions/start")
def start(s: SessionStart):
    return {"session_id": db.start_session(s.console, _now(), s.staff, s.game)}


@app.post("/api/sessions/end")
def end(s: SessionEnd):
    db.end_session(s.session_id, _now(), s.amount)
    return {"ok": True}


@app.get("/api/status")
def status(now: datetime | None = None):
    now = now or _now()
    out = []
    for c in db.consoles():
        rs = db.readings(c, now - timedelta(minutes=15), now + timedelta(seconds=1))
        ss = db.sessions(c, now - timedelta(minutes=15), now)
        out.append({
            "console": c,
            "state": state_from_watts(rs[-1][1]) if rs else "UNKNOWN",
            "watts": rs[-1][1] if rs else None,
            "session_open": any(s.covers(now, now) for s in ss),
            "alerts": alerts(c, rs, ss, now),
        })
    return out


@app.get("/api/report")
def report(day: str | None = None):
    """Billed vs. real play time per console for one day."""
    d = datetime.fromisoformat(day) if day else _now().replace(hour=0, minute=0, second=0)
    start, stop = d, d + timedelta(days=1)
    now = min(_now(), stop)
    rows = []
    for c in db.consoles():
        rs = db.readings(c, start, stop)
        ss = db.sessions(c, start, stop)
        played = play_minutes(rs)
        billed = sum(int(((s.end or now) - max(s.start, start)).total_seconds() // 60) for s in ss)
        lost = unbilled_minutes(rs, ss, now)
        rows.append({
            "console": c, "played_min": played, "billed_min": billed, "unbilled_min": lost,
            "billed_amount": round(sum(s.amount for s in ss), 0),
            "estimated_loss": round(lost / 60 * RATE_PER_HOUR, 0),
            "hourly_play": [play_minutes([r for r in rs if r[0].hour == h]) for h in range(24)],
        })
    return {"day": start.date().isoformat(), "rate_per_hour": RATE_PER_HOUR, "consoles": rows}


@app.get("/")
def dashboard():
    return FileResponse(Path(__file__).parent / "static" / "dashboard.html")
