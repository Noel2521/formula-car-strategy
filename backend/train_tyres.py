"""Run: python train_tyres.py"""
from pathlib import Path

import joblib
import pandas as pd

from src.tyres.model import FEATURES, coverage, evaluate, features, models

ROOT = Path(__file__).resolve().parent


def main() -> None:
    data = features(pd.read_csv(ROOT / "data" / "clean_laps.csv"))
    out = evaluate(data)
    names = list(models())
    errors = pd.DataFrame({n: (out.change_s - out[n]).abs() for n in names})
    overall = errors.mean().sort_values()
    by_race = errors.groupby(out.circuit).mean()
    by_compound = errors.groupby(out.compound).mean()
    best = overall.index[0]
    low, high, held = coverage(out, best)

    text = "\n\n".join([
        f"Laps scored: {len(data)} from {data.session_key.nunique()} races, each held out in turn.",
        "Average error in seconds\n" + overall.round(3).to_string(),
        "By compound\n" + by_compound.round(3).to_string(),
        "By race\n" + by_race.round(3).to_string(),
        f"Best: {best}. 80% range: {low:+.2f} to {high:+.2f} s; it held on {held:.0%} of unseen laps.",
        "This is the net pace change (tyre wear, fuel burn, traffic, driving), not tyre wear alone."])
    (ROOT / "reports").mkdir(exist_ok=True)
    (ROOT / "reports" / "evaluation.txt").write_text(text, encoding="utf-8")
    print(text)

    out.assign(laps_since_ref=data.laps_since_ref, predicted=out[best], low=low, high=high).to_csv(
        ROOT / "reports" / "predictions.csv", index=False)

    if models()[best] is not None:
        (ROOT / "models").mkdir(exist_ok=True)
        model = models()[best].fit(data[FEATURES], data.change_s)
        joblib.dump({"model": model, "features": FEATURES, "range": (low, high)},
                    ROOT / "models" / "tyre_model.joblib")


if __name__ == "__main__":
    main()
