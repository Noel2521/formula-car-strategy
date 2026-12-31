"""Tyre endpoints. /tyres/predict is the interface the strategy simulator will use."""
from pathlib import Path

import joblib
import pandas as pd
from fastapi import APIRouter, HTTPException, Query

ROOT = Path(__file__).resolve().parents[2]
router = APIRouter(prefix="/tyres")
NEED = "No results yet. Run: python train_tyres.py"


def predictions() -> pd.DataFrame:
    file = ROOT / "reports" / "predictions.csv"
    if not file.exists():
        raise HTTPException(404, NEED)
    return pd.read_csv(file)


@router.get("/options")
def options():
    data = predictions()
    return {c: sorted(g.compound.unique()) for c, g in data.groupby("circuit")}


@router.get("/compare")
def compare(circuit: str, compound: str):
    """Held-out predictions against real laps, by laps since the reference."""
    data = predictions()
    rows = data[(data.circuit == circuit) & (data.compound == compound)]
    if rows.empty:
        raise HTTPException(404, "No laps for that circuit and compound.")
    low, high = rows.low.iloc[0], rows.high.iloc[0]
    by_lap = rows.assign(step=rows.laps_since_ref.round().astype(int)).groupby("step").agg(
        actual=("change_s", "median"), predicted=("predicted", "median"), laps=("change_s", "size"))
    by_lap = by_lap[by_lap.laps >= 3].reset_index()
    return {"rows": by_lap.to_dict("records"), "low": float(low), "high": float(high), "laps": len(rows),
            "model_error": float((rows.change_s - rows.predicted).abs().mean()),
            "no_change_error": float(rows.change_s.abs().mean())}


@router.get("/predict")
def predict(compound: str = Query(pattern="^(SOFT|MEDIUM|HARD)$"), laps_since_ref: float = Query(gt=0, le=60),
            tyre_age: int = Query(ge=0, le=80), lap_number: int = Query(ge=1, le=90)):
    file = ROOT / "models" / "tyre_model.joblib"
    if not file.exists():
        raise HTTPException(404, NEED)
    saved = joblib.load(file)
    row = {"laps_since_ref": laps_since_ref, "tyre_age": tyre_age, "lap_number": lap_number,
           **{c.lower(): int(compound == c) for c in ("SOFT", "MEDIUM", "HARD")}}
    change = float(saved["model"].predict(pd.DataFrame([row])[saved["features"]])[0])
    low, high = saved["range"]
    return {"change_s": change, "low_s": change + low, "high_s": change + high,
            "meaning": "net pace change from the stint's first three clean laps"}
