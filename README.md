# Game Zone Monitor 🎮

[![tests](https://github.com/kamrul12063/gamezone-monitor/actions/workflows/tests.yml/badge.svg)](https://github.com/kamrul12063/gamezone-monitor/actions/workflows/tests.yml) ![Python](https://img.shields.io/badge/Python-3.11%20%7C%203.12-3776AB?logo=python&logoColor=white) ![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)

Game zone owners rent consoles by the hour, but they can't be there all day.
A console plays for **6 hours**, the staff records **5 hours**, and one hour of
rent disappears.

This system measures **real play time from the console's power draw** and
compares it with what the staff billed. The owner sees the gap live on a
dashboard and gets alerts.

![dashboard](docs/dashboard.jpg)

## How it works

```
Console power ─► ESP32 + PZEM-004T ──(Wi-Fi, every 1 min)──► FastAPI + SQLite ──► Dashboard + alerts
Staff ─► start / end session (time, game, amount) ────────────┘
```

| Power draw | State |
|---|---|
| < 15 W | OFF / rest mode |
| 15–100 W | IDLE (home screen) |
| ≥ 100 W | PLAYING |

The thresholds are in `gamezone/logic.py`; measure your own console and adjust them.
The sensor sits on the power cable, so it **can't be switched off from the
console**. Unplugging it raises a "sensor offline" alert.

### Alerts
- Console **playing for 5+ minutes without an open session** (unbilled play)
- **Sensor offline** for more than 3 minutes (unplugged / tampered)
- **Session still open but console off** (forgotten session)

### Daily report
Per console: real play time, billed time, unbilled minutes, billed amount and
**estimated loss** (unbilled hours × hourly rate), plus a busy-hours chart.

## Run the demo (no hardware)

```bash
pip install -r requirements.txt
python -m gamezone.simulate --day 2026-11-30      # 5 consoles, including cheating cases
uvicorn gamezone.app:app --reload
# open http://127.0.0.1:8000/?at=2026-11-30T21:20
python -m pytest
```

Demo scenarios: PS5-1 honest · PS5-2 **1 hour not billed** · PS5-3 **late play
with no session** · PS5-4 mostly idle · PS5-5 **sensor unplugged** for 2 hours.

## Run with Docker

```bash
docker build -t gamezone-monitor .
docker run -d --name gamezone -p 8000:8000 -e SEED_DEMO=1 -v gamezone-data:/data gamezone-monitor
# open http://127.0.0.1:8000/docs  (API)  or  http://127.0.0.1:8000/  (dashboard)
docker logs gamezone
docker stop gamezone && docker rm gamezone
```

- Small `python:3.12-slim` image with only FastAPI and uvicorn; tests and docs stay out (`.dockerignore`).
- Runs as a non-root user; the SQLite database lives in the `gamezone-data` volume, so data survives restarts.
- Settings come from environment variables: `GAMEZONE_DB`, `DEVICE_KEY`, `RATE_PER_HOUR`. Set your own `DEVICE_KEY` in production.
- `SEED_DEMO=1` fills the database with one simulated day (today) before the API starts.
- A `HEALTHCHECK` calls `/api/status`, so `docker ps` shows `healthy`.

## API

| Method | Path | Body |
|---|---|---|
| POST | `/api/readings` | `{console, watts, key}` (from ESP32) |
| POST | `/api/sessions/start` | `{console, staff, game}` |
| POST | `/api/sessions/end` | `{session_id, amount}` |
| GET | `/api/status` | live state + alerts |
| GET | `/api/report?day=YYYY-MM-DD` | billed vs. real |

Interactive docs: `/docs`.

## Hardware (per console, about 1,000–1,500 BDT)

ESP32 dev board + PZEM-004T v3 (with current coil) + 5 V supply. Firmware:
[`firmware/console_power_sensor.ino`](firmware/console_power_sensor.ino).
⚠️ Have the mains wiring done by an electrician.

## Next steps
- Telegram / WhatsApp alerts to the owner
- Staff mobile page for start/stop sessions
- Same idea for PC cafés, VR, AC rooms, or factory machines (OEE)

## WordPress backend

Prefer WordPress? The [gamezone-monitor-wp](https://github.com/kamrul12063/gamezone-monitor-wp)
plugin gives the same dashboard, staff sessions and REST endpoint for the ESP32 sensors.
