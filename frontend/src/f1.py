"""Fastest lap of two drivers from the OpenF1 API (unofficial, 2023 onwards)."""
import time
from datetime import datetime, timedelta

import numpy as np
import pandas as pd
import requests

API = "https://api.openf1.org/v1/"
NAMES = {"Q": "Qualifying", "R": "Race", "FP1": "Practice 1", "FP2": "Practice 2", "FP3": "Practice 3"}


def get(path: str) -> list:
    time.sleep(0.4)  # stay under the free rate limit
    reply = requests.get(API + path, timeout=30)
    if reply.status_code == 401:
        raise ValueError("OpenF1 is closed to free users while a live session is running.")
    if reply.status_code == 404:
        return []
    reply.raise_for_status()
    return reply.json()


def fastest_laps(year: int, event: str, session: str, drivers: list) -> tuple:
    wanted = event.strip().lower()
    found = [s for s in get(f"sessions?year={year}&session_name={NAMES[session]}")
             if any(wanted in str(s.get(k, "")).lower()
                    for k in ("country_name", "location", "circuit_short_name"))]
    if not found:
        raise ValueError(f"No {NAMES[session]} session found for {event} {year}.")
    meet = max(found, key=lambda s: s["date_start"])
    key = meet["session_key"]
    frames, labels = [], []
    for number, code in enumerate(drivers, 1):
        who = get(f"drivers?session_key={key}&name_acronym={code}")
        if not who:
            raise ValueError(f"Driver {code} is not in this session.")
        car = who[0]["driver_number"]
        laps = [l for l in get(f"laps?session_key={key}&driver_number={car}")
                if l["lap_duration"] and l["date_start"] and not l["is_pit_out_lap"]]
        if not laps:
            raise ValueError(f"No timed lap found for {code}.")
        best = min(laps, key=lambda l: l["lap_duration"])
        start, total = datetime.fromisoformat(best["date_start"]), best["lap_duration"]
        end = start + timedelta(seconds=total)
        fmt = "%Y-%m-%dT%H:%M:%S.%f"
        data = get(f"car_data?session_key={key}&driver_number={car}"
                   f"&date>{start.strftime(fmt)}&date<{end.strftime(fmt)}")
        if len(data) < 20:
            raise ValueError(f"Telemetry for {code} is missing.")
        t = [(datetime.fromisoformat(d["date"]) - start).total_seconds() for d in data]
        t_full = [0.0, *t, total]  # pin the lap to its official time
        frame = {"lap": number, "time": t_full, "team": who[0].get("team_name"),
                 "colour": "#" + (who[0].get("team_colour") or "BBBBBB")}
        for col in ("speed", "throttle", "brake"):
            frame[col] = np.clip(np.interp(t_full, t, [d[col] or 0 for d in data]), 0,
                                 None if col == "speed" else 100)
        where = get(f"location?session_key={key}&driver_number={car}"
                    f"&date>{start.strftime(fmt)}&date<{end.strftime(fmt)}")
        if len(where) > 20:  # car position, for the track map
            tw = [(datetime.fromisoformat(d["date"]) - start).total_seconds() for d in where]
            for col in ("x", "y"):
                frame[col] = np.interp(t_full, tw, [d[col] for d in where])
        frames.append(pd.DataFrame(frame))
        labels.append(f"Lap {number}: {code}, official {total:.3f} s")
    title = f"{year} {meet['location']}, {NAMES[session]}. " + ". ".join(labels)
    return pd.concat(frames).to_csv(index=False).encode(), title
