import pandas as pd

from src.tyres.model import evaluate, features


def laps():
    return pd.DataFrame([{"session_key": race, "circuit": str(race), "driver_number": d, "stint_number": 1,
                          "lap_number": n, "tyre_age": n, "compound": "HARD", "lap_time_s": 80 + race + 0.05 * n}
                         for race in (1, 2, 3) for d in (1, 2) for n in range(2, 22)])


def test_reference_laps_are_not_scored():
    data = features(laps())
    assert data.lap_number.min() == 5
    assert round(data[data.lap_number == 5].change_s.iloc[0], 3) == 0.1


def test_learns_trend_on_unseen_race():
    out = evaluate(features(laps()))
    assert (out.change_s - out["linear"]).abs().mean() < 0.05
