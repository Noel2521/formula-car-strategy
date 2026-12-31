"""Run: python build_tyre_data.py 2024 2025"""
import sys
from pathlib import Path

import pandas as pd

from src.tyres.clean import clean
from src.tyres.download import race_tables, races

ROOT = Path(__file__).resolve().parent


def main(years: list) -> None:
    frames, report = [], []
    for year in years:
        for race in races(year):
            name = f"{year} {race['circuit_short_name']}"
            print("Loading", name, flush=True)
            try:
                frame, counts = clean(race_tables(race["session_key"]))
            except Exception as err:  # keep going, and record the failure
                report.append({"race": name, "error": str(err)})
                continue
            report.append({"race": name} | counts)
            if len(frame):
                frames.append(frame.assign(year=year, circuit=race["circuit_short_name"],
                                           session_key=race["session_key"]))
    if not frames:
        sys.exit("No usable data. Check your internet connection and try again.")
    (ROOT / "reports").mkdir(exist_ok=True)
    data = pd.concat(frames)
    data.to_csv(ROOT / "data" / "clean_laps.csv", index=False)
    table = pd.DataFrame(report).fillna(0)
    table.to_csv(ROOT / "reports" / "quality.csv", index=False)
    print(f"\n{len(data)} clean laps from {data.session_key.nunique()} races")
    print(data.compound.value_counts().to_string())


if __name__ == "__main__":
    main([int(y) for y in sys.argv[1:]] or [2025])
