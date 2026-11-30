"""Fill the database with one realistic day for 5 consoles, including cheating.

    python -m gamezone.simulate            # writes gamezone.db for today

Scenarios:
  PS5-1  honest: every play has a session
  PS5-2  staff bills 5 h, console plays ~6 h (1 h lost)
  PS5-3  late evening play with no session at all
  PS5-4  idle most of the day
  PS5-5  sensor unplugged in the afternoon
"""
from __future__ import annotations

import argparse
import random
from datetime import datetime, timedelta

from .db import DB


def day_plan(console: str) -> list[tuple[int, int, bool]]:
    """(start_hour_min, minutes, billed)"""
    return {
        "PS5-1": [(11 * 60, 120, True), (15 * 60, 90, True), (19 * 60, 150, True)],
        "PS5-2": [(12 * 60, 180, True), (16 * 60, 60, False), (18 * 60, 120, True)],
        "PS5-3": [(13 * 60, 120, True), (21 * 60, 75, False)],
        "PS5-4": [(17 * 60, 45, True)],
        "PS5-5": [(10 * 60, 120, True), (14 * 60, 180, True)],
    }[console]


def simulate(db: DB, day: datetime, seed: int = 1) -> None:
    rng = random.Random(seed)
    rows = []
    for console in ["PS5-1", "PS5-2", "PS5-3", "PS5-4", "PS5-5"]:
        plan = day_plan(console)
        playing = {m for s, n, _ in plan for m in range(s, s + n)}
        for minute in range(10 * 60, 23 * 60):
            if console == "PS5-5" and 15 * 60 <= minute < 17 * 60:
                continue                                     # sensor unplugged
            if minute in playing:
                watts = rng.uniform(160, 215)
            elif rng.random() < 0.15:
                watts = rng.uniform(55, 80)                  # menu / idle
            else:
                watts = rng.uniform(0.3, 2)                  # rest mode
            rows.append((console, day + timedelta(minutes=minute), round(watts, 1)))
        for start, minutes, billed in plan:
            if billed:
                t0 = day + timedelta(minutes=start)
                sid = db.start_session(console, t0, staff=rng.choice(["Rafi", "Sumon"]), game="EA FC 25")
                db.end_session(sid, t0 + timedelta(minutes=minutes), amount=round(minutes / 60 * 120))
    db.add_readings(rows)


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--db", default="gamezone.db")
    p.add_argument("--day", default=None, help="YYYY-MM-DD, default today")
    a = p.parse_args()
    day = datetime.fromisoformat(a.day) if a.day else datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    simulate(DB(a.db), day)
    print(f"Simulated {day:%Y-%m-%d} into {a.db}")


if __name__ == "__main__":
    main()
