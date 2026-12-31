import pandas as pd
import streamlit as st

from src.f1 import fastest_laps

st.subheader("Real F1 data")
with st.form("f1"):
    a, b, c = st.columns(3)
    d, e, g, h = st.columns(4)
    year = a.number_input("Year", 2023, 2026, 2025)
    event = b.text_input("Grand Prix", "Italy")
    session = c.selectbox("Session", ["Q", "R", "FP1", "FP2", "FP3"])
    one = d.text_input("Driver 1", "VER").strip().upper()
    two = e.text_input("Driver 2", "NOR").strip().upper()
    three = g.text_input("Driver 3, optional", "").strip().upper()
    four = h.text_input("Driver 4, optional", "").strip().upper()
    load = st.form_submit_button("Load fastest laps", type="primary")
if load:
    try:
        with st.spinner("Downloading. The first load of a session is slow."):
            csv, title = fastest_laps(int(year), event, session, [c for c in (one, two, three, four) if c])
    except Exception as err:
        st.error(f"Could not load this session. Check the names and your internet. ({err})")
        st.stop()
    st.session_state.clear()
    st.session_state.update(csv=csv, source=title)
    st.switch_page("views/analysis.py")

st.subheader("Upload a session")
file = st.file_uploader("CSV with lap, time (s) and speed (km/h). Distance in metres is optional.",
                        type="csv")
if file:
    try:
        raw = pd.read_csv(file)
    except Exception as err:
        st.error(f"Could not read this file. Export it as CSV and retry. ({err})")
        st.stop()
    names, options = {}, ["Not logged"] + list(raw.columns)
    for key in ("lap", "time", "speed", "distance", "throttle", "brake"):
        guess = next((i for i, c in enumerate(options) if key in c.lower()), 0)
        choice = st.selectbox(key.title(), options, index=guess)
        if choice != "Not logged":
            names[key] = choice
    if st.button("Analyse session", type="primary",
                 disabled=not {"lap", "time", "speed"} <= names.keys()):
        frame = pd.DataFrame({k: raw[v] for k, v in names.items()})
        st.session_state.clear()
        st.session_state["csv"] = frame.to_csv(index=False).encode()
        st.switch_page("views/analysis.py")
if st.session_state.get("csv") and st.button("Return to demo data"):
    st.session_state.clear()
    st.rerun()
