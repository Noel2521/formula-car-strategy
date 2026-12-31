import plotly.graph_objects as go
import requests
import streamlit as st

from src.api import URL


def get(path: str, **params):
    try:
        reply = requests.get(f"{URL}/tyres/{path}", params=params, timeout=30)
    except requests.RequestException:
        st.error("The backend is not responding. Start it, then reload this page.")
        st.stop()
    if not reply.ok:
        st.error(reply.json().get("detail", "Request failed."))
        st.stop()
    return reply.json()


st.subheader("Tyres: pace change through a stint")
options = get("options")
a, b = st.columns(2)
circuit = a.selectbox("Circuit", list(options))
compound = b.selectbox("Compound", options[circuit])
r = get("compare", circuit=circuit, compound=compound)

c, d, e = st.columns(3)
c.metric("Model error", f"{r['model_error']:.3f} s")
d.metric("No-change error", f"{r['no_change_error']:.3f} s")
e.metric("Laps scored", r["laps"])
if r["model_error"] >= r["no_change_error"]:
    st.warning("Here the model does no better than assuming pace stays the same.")

if not r["rows"]:
    st.info("Too few laps to chart this combination.")
    st.stop()
x = [row["step"] for row in r["rows"]]
predicted = [row["predicted"] for row in r["rows"]]
fig = go.Figure()
fig.add_scatter(x=x, y=[p + r["high"] for p in predicted], line=dict(width=0), showlegend=False, hoverinfo="skip")
fig.add_scatter(x=x, y=[p + r["low"] for p in predicted], line=dict(width=0), fill="tonexty",
                fillcolor="rgba(225,6,0,0.18)", name="80% range for a single lap")
fig.add_scatter(x=x, y=predicted, name="Predicted", line=dict(color="#E10600", width=3))
fig.add_scatter(x=x, y=[row["actual"] for row in r["rows"]], name="Real, median", line=dict(color="#F2F2F2"))
fig.update_layout(height=460, paper_bgcolor="#0C0D10", plot_bgcolor="#0C0D10", font=dict(color="#8B8F98"),
                  hovermode="x unified", legend=dict(orientation="h", y=1.1), margin=dict(l=60, r=10, t=20, b=45))
fig.update_xaxes(title="Laps after the reference laps", gridcolor="#24262C")
fig.update_yaxes(title="Change in lap time (s), higher is slower", gridcolor="#24262C")
st.plotly_chart(fig, theme=None, config={"displayModeBar": False})
st.caption("Each race was predicted by a model trained on the other races. The value is net pace change "
           "(tyre wear, fuel burn, traffic, driving), not tyre wear alone. Later laps have fewer cars behind them.")
