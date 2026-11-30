import os
from datetime import datetime, timedelta

os.environ["GAMEZONE_DB"] = ":memory:"

from fastapi.testclient import TestClient  # noqa: E402

from gamezone import app as appmod  # noqa: E402
from gamezone.logic import Session, alerts, state_from_watts, unbilled_minutes  # noqa: E402
from gamezone.simulate import simulate  # noqa: E402

DAY = datetime(2026, 11, 30)


def test_state_thresholds():
    assert state_from_watts(1) == "OFF"
    assert state_from_watts(60) == "IDLE"
    assert state_from_watts(190) == "PLAYING"


def test_unbilled_minutes():
    t0 = DAY.replace(hour=12)
    readings = [(t0 + timedelta(minutes=i), 190) for i in range(60)]
    sessions = [Session("PS5-1", t0, t0 + timedelta(minutes=45))]
    assert unbilled_minutes(readings, sessions, t0 + timedelta(hours=2)) == 15


def test_open_session_covers_current_minute():
    t0 = DAY.replace(hour=12)
    assert Session("PS5-4", t0, None).covers(t0 + timedelta(minutes=10), t0 + timedelta(minutes=10))
    assert not Session("PS5-4", t0, t0 + timedelta(minutes=10)).covers(t0 + timedelta(minutes=10), t0 + timedelta(hours=1))


def test_alert_for_play_without_session_and_offline_sensor():
    now = DAY.replace(hour=20)
    readings = [(now - timedelta(minutes=i), 190) for i in range(10, 0, -1)]
    assert any("without an open session" in a for a in alerts("PS5-3", readings, [], now))
    assert any("offline" in a for a in alerts("PS5-5", readings, [], now + timedelta(minutes=10)))


def test_report_finds_the_lost_hour():
    simulate(appmod.db, DAY)
    client = TestClient(appmod.app)
    rep = {c["console"]: c for c in client.get("/api/report", params={"day": "2026-11-30"}).json()["consoles"]}
    assert rep["PS5-1"]["unbilled_min"] == 0
    assert rep["PS5-2"]["unbilled_min"] == 60
    assert rep["PS5-3"]["unbilled_min"] == 75
    assert rep["PS5-2"]["estimated_loss"] == 120


def test_device_key_required():
    client = TestClient(appmod.app)
    assert client.post("/api/readings", json={"console": "PS5-9", "watts": 10, "key": "wrong"}).status_code == 401
    assert client.post("/api/readings", json={"console": "PS5-9", "watts": 10, "key": "demo-key"}).json()["state"] == "OFF"
