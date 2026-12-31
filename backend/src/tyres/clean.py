"""Turn raw tables into one row per usable green-flag lap, counting every removal."""
import pandas as pd

DRY = ("SOFT", "MEDIUM", "HARD")


def neutralised_laps(messages: list, last_lap: int) -> set:
    """Lap numbers run under safety car, virtual safety car or red flag."""
    laps, start = set(), None
    for m in sorted(messages, key=lambda m: m["date"]):
        text, lap = (m.get("message") or "").upper(), m.get("lap_number")
        if lap is None:
            continue
        began = m.get("flag") == "RED" or ("SAFETY CAR" in text and "DEPLOYED" in text)
        ended = ("SAFETY CAR IN THIS LAP" in text or "VSC ENDING" in text
                 or "VIRTUAL SAFETY CAR ENDING" in text
                 or (m.get("flag") in ("GREEN", "CLEAR") and m.get("scope") == "Track"))
        if began and start is None:
            start = lap
        elif ended and start is not None:
            laps.update(range(start, lap + 2))  # include the restart lap
            start = None
    if start is not None:
        laps.update(range(start, last_lap + 1))
    return laps


def clean(tables: dict) -> tuple:
    laps = pd.DataFrame(tables["laps"])
    counts = {"raw laps": len(laps)}
    if laps.empty or not tables["stints"]:
        return pd.DataFrame(), counts | {"race skipped, no data": len(laps)}
    if any(s.get("compound") in ("INTERMEDIATE", "WET") for s in tables["stints"]):
        return pd.DataFrame(), counts | {"race skipped, wet tyres used": len(laps)}

    stints = pd.DataFrame(tables["stints"]).dropna(subset=["lap_start", "lap_end"])
    df = laps.merge(stints[["driver_number", "stint_number", "lap_start", "lap_end",
                            "compound", "tyre_age_at_start"]], on="driver_number")
    df = df[df.lap_number.between(df.lap_start, df.lap_end)]
    df = df.drop_duplicates(["driver_number", "lap_number"])
    counts["no stint information"] = len(laps) - len(df)
    df["tyre_age"] = df.tyre_age_at_start + df.lap_number - df.lap_start

    def drop(mask, reason):
        nonlocal df
        counts[reason] = int(mask.sum())
        df = df[~mask]

    drop(df.lap_duration.isna() | df.tyre_age.isna(), "missing lap time or tyre age")
    drop(df.lap_number == 1, "first lap")
    pit = {(p["driver_number"], p["lap_number"] + k) for p in tables["pit"] for k in (0, 1)}
    in_pit = pd.Series([(d, n) in pit for d, n in zip(df.driver_number, df.lap_number)], index=df.index)
    drop(df.is_pit_out_lap.fillna(False).astype(bool) | in_pit, "pit in or out lap")
    slow = neutralised_laps(tables["race_control"], int(laps.lap_number.max()))
    drop(df.lap_number.isin(slow), "safety car or red flag")
    drop(~df.compound.isin(DRY), "not a dry compound")
    median = df.groupby("driver_number").lap_duration.transform("median")
    drop(df.lap_duration > 1.07 * median, "over 107% of driver median")
    counts["kept"] = len(df)

    temps = [w["track_temperature"] for w in tables["weather"] if w.get("track_temperature") is not None]
    df = df.assign(track_temp_c=sum(temps) / len(temps) if temps else None)
    return df[["driver_number", "lap_number", "stint_number", "compound", "tyre_age",
               "track_temp_c", "lap_duration"]].rename(columns={"lap_duration": "lap_time_s"}), counts
