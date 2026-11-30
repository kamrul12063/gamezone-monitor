"""Business rules: console state from power draw, billed vs. real play time, alerts.

Power thresholds for a game console (measure your own model and adjust):
  < 15 W   OFF / rest mode
  15-100 W IDLE (home screen, menus)
  >= 100 W PLAYING
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta

OFF_MAX_W = 15
IDLE_MAX_W = 100
READING_INTERVAL = timedelta(minutes=1)
SENSOR_TIMEOUT = timedelta(minutes=3)


def state_from_watts(watts: float) -> str:
    if watts < OFF_MAX_W:
        return "OFF"
    if watts < IDLE_MAX_W:
        return "IDLE"
    return "PLAYING"


@dataclass
class Session:
    console: str
    start: datetime
    end: datetime | None
    staff: str = ""
    amount: float = 0.0

    def covers(self, ts: datetime, now: datetime) -> bool:
        if self.end is None:                       # open session: start .. now (inclusive)
            return self.start <= ts <= now
        return self.start <= ts < self.end


def play_minutes(readings: list[tuple[datetime, float]]) -> int:
    return sum(1 for _, w in readings if state_from_watts(w) == "PLAYING")


def unbilled_minutes(readings: list[tuple[datetime, float]], sessions: list[Session], now: datetime) -> int:
    """Minutes the console was PLAYING while no billed session was open."""
    return sum(
        1 for ts, w in readings
        if state_from_watts(w) == "PLAYING" and not any(s.covers(ts, now) for s in sessions)
    )


def alerts(console: str, readings: list[tuple[datetime, float]], sessions: list[Session], now: datetime) -> list[str]:
    out = []
    if not readings or now - readings[-1][0] > SENSOR_TIMEOUT:
        out.append(f"{console}: sensor offline (unplugged?)")
        return out
    recent = [r for r in readings if now - r[0] <= timedelta(minutes=10)]
    unbilled = unbilled_minutes(recent, sessions, now)
    if unbilled >= 5:
        out.append(f"{console}: playing {unbilled} min without an open session")
    open_sessions = [s for s in sessions if s.end is None]
    if open_sessions and state_from_watts(readings[-1][1]) == "OFF":
        out.append(f"{console}: session still open but console is off")
    return out
