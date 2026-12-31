"""Predict how lap time changes through a stint, compared with its first three clean laps."""
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import HuberRegressor
from sklearn.model_selection import LeaveOneGroupOut

FEATURES = ["laps_since_ref", "tyre_age", "lap_number", "soft", "medium", "hard"]
REF_LAPS = 3


def features(laps: pd.DataFrame) -> pd.DataFrame:
    """Only information known by the third clean lap of a stint is used as the reference."""
    rows = []
    for _, stint in laps.groupby(["session_key", "driver_number", "stint_number"]):
        stint = stint.sort_values("lap_number")
        if len(stint) <= REF_LAPS:
            continue
        ref, later = stint.iloc[:REF_LAPS], stint.iloc[REF_LAPS:]
        rows.append(later.assign(change_s=later.lap_time_s - ref.lap_time_s.mean(),
                                 laps_since_ref=later.lap_number - ref.lap_number.mean()))
    out = pd.concat(rows, ignore_index=True)
    for name in ("soft", "medium", "hard"):
        out[name] = (out.compound == name.upper()).astype(int)
    return out


def models() -> dict:
    return {"no change": None,
            "linear": HuberRegressor(max_iter=1000),
            "boosted trees": HistGradientBoostingRegressor(loss="absolute_error", max_depth=3,
                                                           learning_rate=0.05, max_iter=200, random_state=0)}


def evaluate(data: pd.DataFrame) -> pd.DataFrame:
    """Hold out one whole race at a time and predict it from all the others."""
    out = data[["session_key", "circuit", "compound", "change_s"]].copy()
    for name, model in models().items():
        out[name] = 0.0
        if model is None:
            continue
        for train, test in LeaveOneGroupOut().split(data, groups=data.session_key):
            model.fit(data.iloc[train][FEATURES], data.iloc[train].change_s)
            out.loc[out.index[test], name] = model.predict(data.iloc[test][FEATURES])
    return out


def coverage(out: pd.DataFrame, name: str) -> tuple:
    """80% range taken from the errors on other races, and how often it held."""
    error = out.change_s - out[name]
    inside = np.zeros(len(out), dtype=bool)
    for key in out.session_key.unique():
        here = (out.session_key == key).to_numpy()
        low, high = np.quantile(error[~here], [0.1, 0.9])
        inside[here] = error[here].between(low, high)
    low, high = np.quantile(error, [0.1, 0.9])
    return float(low), float(high), float(inside.mean())
