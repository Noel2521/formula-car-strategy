import streamlit as st

st.subheader("About")
st.write("Formula Car Strategy compares two laps from a data logger and shows where time was lost.")
st.subheader("How it works")
st.write("Both laps are resampled onto the same distance points. The gap is the difference in "
         "elapsed time at each point. Sections are fixed 150 m blocks, not detected corners.")
st.subheader("Current limits")
st.write("It analyses driving performance. It does not yet plan pit stops or race strategy.")
