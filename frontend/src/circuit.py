"""Circuit facts worked out from the reference lap, and an offline copy of the last F1 load."""
from pathlib import Path

import numpy as np
import streamlit as st

SAVED = Path(__file__).resolve().parent.parent / "saved"


def braking_zones(speed, drop: float = 25) -> int:
    """Count places where speed falls by `drop` km/h and then recovers by as much."""
    count, high, low, slowing = 0, speed[0], speed[0], False
    for v in speed:
        if not slowing:
            high = max(high, v)
            if high - v > drop:
                slowing, low = True, v
        else:
            low = min(low, v)
            if v - low > drop:
                count, slowing, high = count + 1, False, v
    return count


def saved_controls():
    """Keep the last F1 session on disk and let the sidebar switch to it, offline."""
    state = st.session_state
    title = state.get("source", "")
    if title.startswith("20") and state.get("csv"):
        SAVED.mkdir(exist_ok=True)
        (SAVED / "last.csv").write_bytes(state["csv"])
        (SAVED / "last.txt").write_text(title, encoding="utf-8")
    elif (SAVED / "last.csv").exists():
        if st.sidebar.button("Show saved F1 circuit", type="primary", width="stretch"):
            state.clear()
            state.update(csv=(SAVED / "last.csv").read_bytes(),
                         source=(SAVED / "last.txt").read_text(encoding="utf-8"))
            st.rerun()
    if state.get("csv") and st.sidebar.button("Show synthetic demo", width="stretch"):
        state.clear()
        st.rerun()


def facts(r: dict):
    x, speed = np.array(r["distance"]), np.array(r["ref_speed"])
    rows = [("Lap length", f"{x[-1] / 1000:.2f} km"),
            ("Braking zones", f"{braking_zones(speed)}"),
            ("Top speed", f"{speed.max():.0f} km/h"),
            ("Slowest corner", f"{speed.min():.0f} km/h at {x[speed.argmin()]:.0f} m"),
            ("Average speed", f"{3.6 * x[-1] / r['ref_time']:.0f} km/h")]
    if "ref_throttle" in r:
        full = np.array(r["ref_throttle"]) > 98
        best = run = 0.0
        for is_full, step in zip(full[1:], np.diff(x)):
            run = run + step if is_full else 0.0
            best = max(best, run)
        rows.append(("Longest full throttle", f"{best:.0f} m"))
    st.sidebar.markdown(
        '<div style="margin:20px 0 6px;font-weight:700">Circuit, from the reference lap</div>'
        + "".join(f'<div style="display:flex;justify-content:space-between;gap:8px;padding:6px 0;'
                  f'border-bottom:1px solid #2A2D34;font-size:14px"><span style="color:#8B8F98">{k}</span>'
                  f"<b>{v}</b></div>" for k, v in rows), unsafe_allow_html=True)
