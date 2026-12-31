import streamlit as st

from src import circuit, data, ui

st.set_page_config(page_title="Formula Car Strategy", layout="wide",
                   initial_sidebar_state="expanded")
ui.load_css()
ui.show(ui.html("brand"))

page = st.navigation([
    st.Page("views/home.py", title="Pit wall", default=True),
    st.Page("views/analysis.py", title="Lap analysis"),
    st.Page("views/sections.py", title="Sections"),
    st.Page("views/tyres.py", title="Tyres"),
    st.Page("views/upload.py", title="Upload data"),
    st.Page("views/about.py", title="About"),
], position="top")

circuit.saved_controls()
r = data.current()
with st.sidebar:
    source = st.session_state.get("source") or ("Your uploaded session" if st.session_state.get("csv") else "Synthetic demo data")
    ui.show(ui.html("sidebar", source=source.replace(". ", "<br>"), ref=r["ref"], cmp=r["cmp"],
                    ref_time=r["ref_time"], cmp_time=r["cmp_time"]))

circuit.facts(r)
page.run()
