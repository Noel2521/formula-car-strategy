import requests
import streamlit as st

from src import api


def current() -> dict:
    """Result for the loaded session and chosen laps, shared by every page."""
    state = st.session_state
    try:
        return api.analyse(state.get("csv"), state.get("ref"), state.get("cmp"))
    except ValueError as err:
        st.error(str(err))
        if st.button("Return to demo data"):
            state.clear()
            st.rerun()
    except requests.RequestException:
        st.error("The backend is not responding. Start it, then reload this page.")
    st.stop()


def sections(r: dict, size: float = 150) -> list:
    """(start, end, change in gap) for each block of track."""
    out, start = [], 0.0
    while start < r["distance"][-1]:
        idx = [i for i, d in enumerate(r["distance"]) if start <= d < start + size]
        if len(idx) > 1:
            out.append((start, r["distance"][idx[-1]], r["delta"][idx[-1]] - r["delta"][idx[0]]))
        start += size
    return out
