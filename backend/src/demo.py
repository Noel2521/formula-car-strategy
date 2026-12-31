import numpy as np
import pandas as pd


def demo_data() -> pd.DataFrame:
    """Two synthetic laps of an invented 1.2 km track."""
    d = np.arange(0, 1201, 4.0)
    frames = []
    for lap, corners in ((1, [(250, 62), (600, 48), (950, 70)]),
                         (2, [(238, 58), (600, 43), (950, 69)])):
        v = np.full_like(d, 118.0)
        for pos, vmin in corners:
            width = np.where(d < pos, 45, 80)  # brake harder than accelerate
            v -= (118 - vmin) * np.exp(-((d - pos) / width) ** 2)
        slope = np.gradient(v, d)
        t = np.concatenate([[0], np.cumsum(np.diff(d) / ((v[1:] + v[:-1]) / 7.2))])
        frames.append(pd.DataFrame({
            "lap": lap, "time": t, "distance": d, "speed": v,
            "throttle": np.where(slope < -0.05, 0, 100),
            "brake": np.where(slope < -0.15, 100, 0)}))
    return pd.concat(frames, ignore_index=True)
