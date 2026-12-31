import streamlit as st
from plotly.subplots import make_subplots

from src import data, ui

base = data.current()
left, right, _ = st.columns([1, 1, 4])
ref = left.selectbox("Reference lap", base["laps"], index=base["laps"].index(base["ref"]))
others = [n for n in base["laps"] if n != ref]
cmp = right.selectbox("Compared lap", others,
                      index=others.index(base["cmp"]) if base["cmp"] in others else 0)
if (ref, cmp) != (base["ref"], base["cmp"]):
    st.session_state.update(ref=ref, cmp=cmp)
    st.rerun()

ui.stats(base)
chart, side = st.columns([4, 1], gap="large")
fig = make_subplots(rows=2, cols=1, shared_xaxes=True, row_heights=[0.68, 0.32],
                    vertical_spacing=0.05)
for key, colour in (("ref", "#F2F2F2"), ("cmp", "#E10600")):
    fig.add_scatter(x=base["distance"], y=base[f"{key}_speed"], name=f"Lap {base[key]}",
                    line=dict(color=colour), row=1, col=1)
fig.add_scatter(x=base["distance"], y=base["delta"], name="Gap (s)", showlegend=False,
                line=dict(color="#E10600"), row=2, col=1)
for s in base["sections"]:
    fig.add_vrect(x0=s["start"], x1=s["end"], fillcolor="white", opacity=0.06, line_width=0)
fig.update_layout(height=500, paper_bgcolor="#0C0D10", plot_bgcolor="#0C0D10",
                  hovermode="x unified", font=dict(color="#8B8F98", family="Titillium Web"),
                  margin=dict(l=60, r=10, t=30, b=45), legend=dict(orientation="h", y=1.08))
fig.update_xaxes(gridcolor="#24262C", zeroline=False)
fig.update_yaxes(gridcolor="#24262C", zeroline=False)
fig.update_yaxes(title="Speed (km/h)", row=1, col=1)
fig.update_yaxes(title="Gap (s)", row=2, col=1)
fig.update_xaxes(title="Distance (m)", row=2, col=1)
chart.plotly_chart(fig, theme=None, config={"displayModeBar": False})
with side:
    st.markdown("**Largest time losses**")
    for i, s in enumerate(base["sections"], 1):
        ui.show(ui.html("loss", rank=i, **s))
