import numpy as np
import pandas as pd

from .config import SECTOR


def prepare(df: pd.DataFrame) -> dict:
    """Clean each lap and restart time and distance from zero."""
    laps = {}
    for number, lap in df.groupby("lap"):
        lap = lap.apply(pd.to_numeric, errors="coerce")
        lap = lap.dropna(subset=["time", "speed"]).sort_values("time")
        if len(lap) < 20:
            continue
        lap["time"] -= lap["time"].iloc[0]
        if "distance" not in lap or lap["distance"].isna().any():
            step = lap["time"].diff().fillna(0)
            mean_speed = lap["speed"].rolling(2, min_periods=1).mean() / 3.6
            lap["distance"] = (step * mean_speed).cumsum()
        lap["distance"] -= lap["distance"].iloc[0]
        lap = lap.drop_duplicates("distance")
        if lap["distance"].iloc[-1] > SECTOR:
            laps[int(number)] = lap
    return laps


def align(lap: pd.DataFrame, grid: np.ndarray, length: float) -> pd.DataFrame:
    """Resample onto a shared distance grid, correcting small distance drift."""
    x = lap["distance"] * length / lap["distance"].iloc[-1]
    cols = [c for c in ("time", "speed", "throttle", "brake") if c in lap]
    return pd.DataFrame({c: np.interp(grid, x, lap[c].ffill().bfill()) for c in cols})


def first_point(mask: np.ndarray, x: np.ndarray):
    return x[mask.argmax()] if mask.any() else None


def explain(ref, cmp, x, brake_limit) -> str:
    notes = []
    gap = ref["speed"].min() - cmp["speed"].min()
    if gap > 1:
        notes.append(f"minimum speed {gap:.0f} km/h lower")
    if "brake" in ref:
        a = first_point(ref["brake"].values > brake_limit, x)
        b = first_point(cmp["brake"].values > brake_limit, x)
        if a is not None and b is not None and abs(a - b) >= 4:
            notes.append(f"braking {abs(a - b):.0f} m {'earlier' if b < a else 'later'}")
    if "throttle" in ref:
        diff = ref["throttle"].mean() - cmp["throttle"].mean()
        if diff > 3:
            notes.append(f"{diff:.0f}% less average throttle")
    return ", ".join(notes).capitalize() or "Lower speed through the section"
