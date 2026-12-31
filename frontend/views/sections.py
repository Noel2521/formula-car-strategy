import pandas as pd
import streamlit as st

from src import data

r = data.current()
st.subheader("All track sections")
st.dataframe(pd.DataFrame(
    [{"From (m)": round(a), "To (m)": round(b), "Change in gap (s)": round(c, 3)}
     for a, b, c in data.sections(r)]), hide_index=True)
