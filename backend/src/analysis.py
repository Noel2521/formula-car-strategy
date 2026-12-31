import numpy as np
import pandas as pd

from .config import SECTOR, STEP
from .laps import align, explain, prepare


def analyse(data: pd.DataFrame, ref_no=None, cmp_no=None) -> dict:
    laps = prepare(data)
    if len(laps) < 2:
        raise ValueError("At least two complete laps are needed. Check the column matching.")
    if ref_no not in laps:
        ref_no = min(laps, key=lambda n: laps[n]["time"].iloc[-1])
    if cmp_no not in laps or cmp_no == ref_no:
        cmp_no = next(n for n in laps if n != ref_no)
    length = laps[ref_no]["distance"].iloc[-1]
    x = np.arange(0, length, STEP)
    ref, cmp = align(laps[ref_no], x, length), align(laps[cmp_no], x, length)
    delta = cmp["time"] - ref["time"]
    t_ref, t_cmp = (laps[n]["time"].iloc[-1] for n in (ref_no, cmp_no))
    
    
    brake_limit = 0.1 * max(ref["brake"].max(), cmp["brake"].max()) if "brake" in ref else 0
    losses = []
    for start in np.arange(0, length, SECTOR):
        part = (x >= start) & (x < start + SECTOR)
        if part.sum() > 1:
            lost = delta[part].iloc[-1] - delta[part].iloc[0]
            if lost > 0.01:
                losses.append((lost, start, min(start + SECTOR, length), part))
    top = sorted(losses, key=lambda r: r[0], reverse=True)[:3]
    return {
        "laps": list(laps), "ref": ref_no, "cmp": cmp_no,
        "ref_time": float(t_ref), "cmp_time": float(t_cmp),
        **{f"{k}_{c}_trace" if c == "time" else f"{k}_{c}": lap[c].tolist() for k, lap in (("ref", ref), ("cmp", cmp))
           for c in ("time", "throttle", "brake") if c in lap},
        "distance": x.tolist(), "ref_speed": ref["speed"].tolist(),
        "cmp_speed": cmp["speed"].tolist(), "delta": delta.tolist(),
        "sections": [{"start": float(a), "end": float(b), "lost": float(lost),
                      "note": explain(ref[p], cmp[p], x[p], brake_limit)}
                     for lost, a, b, p in top],
    }
