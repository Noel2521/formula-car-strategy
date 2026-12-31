"""Download race data from OpenF1 and cache it, so each request is made only once."""
import json
import time
from pathlib import Path

import requests

API = "https://api.openf1.org/v1/"
RAW = Path(__file__).resolve().parents[2] / "data" / "raw"
TABLES = ("laps", "stints", "pit", "race_control", "weather")


def fetch(path: str, name: str) -> list:
    file = RAW / f"{name}.json"
    if file.exists():
        return json.loads(file.read_text(encoding="utf-8"))
    for attempt in range(5):
        time.sleep(2.2)  # free tier: stay under 30 requests a minute
        reply = requests.get(API + path, timeout=60)
        if reply.status_code != 429:
            break
        time.sleep(30)
    if reply.status_code == 404:
        return []
    reply.raise_for_status()
    RAW.mkdir(parents=True, exist_ok=True)
    file.write_text(reply.text, encoding="utf-8")
    return reply.json()


def races(year: int) -> list:
    found = fetch(f"sessions?year={year}&session_name=Race", f"sessions_{year}")
    return [s for s in found if not s.get("is_cancelled")]


def race_tables(session_key: int) -> dict:
    return {t: fetch(f"{t}?session_key={session_key}", f"{session_key}_{t}") for t in TABLES}
