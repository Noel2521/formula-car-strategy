"""Pit wall: who is ahead, where, and what to look at first."""
import io
import re

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

from src import data, ui

WHITE, RED = "#F2F2F2", "#E10600"
r = data.current()
x = np.array(r["distance"])
found = dict(re.findall(r"Lap (\d+): (\w+)", st.session_state.get("source", "")))
ref, cmp = (found.get(str(r[k]), f"Lap {r[k]}") for k in ("ref", "cmp"))
gap = r["cmp_time"] - r["ref_time"]


def track_position():
    """Reference lap's x/y on the shared distance grid, if the session has it."""
    csv = st.session_state.get("csv")
    if not csv:
        return None
    lap = pd.read_csv(io.BytesIO(csv))
    if not {"x", "y"} <= set(lap.columns):
        return None
    lap = lap[lap["lap"] == r["ref"]].dropna(subset=["x", "y"])
    if len(lap) < 20:
        return None
    speed = lap["speed"].rolling(2, min_periods=1).mean() / 3.6
    dist = (lap["time"].diff().fillna(0) * speed).cumsum()
    dist *= x[-1] / dist.iloc[-1]
    return np.interp(x, dist, lap["x"]), np.interp(x, dist, lap["y"])


def card(title: str, body: str) -> str:
    return f'<div class="card"><h4>{title}</h4>{body}</div>'


def big(value: str, note: str, colour: str = "#fff") -> str:
    return f'<div class="num" style="color:{colour}">{value}</div><div class="sub">{note}</div>'


def rings(channel: str, limit: float) -> str:
    out = ""
    for key, name, colour in (("ref", ref, WHITE), ("cmp", cmp, RED)):
        values = r.get(f"{key}_{channel}")
        if values is None:
            return '<div class="sub">Not logged</div>'
        pct = 100 * (np.array(values) > limit).mean()
        out += (f'<div><div class="ring" style="background:conic-gradient({colour} {pct}%,#2A2D34 0)">'
                f'<b>{pct:.0f}%</b></div><span class="sub">{name}</span></div>')
    return f'<div class="pair">{out}</div>'


edges = np.linspace(0, x[-1], 4)
thirds = (np.diff(np.interp(edges, x, r["cmp_time_trace"]))
          - np.diff(np.interp(edges, x, r["ref_time_trace"])))
rows = "".join(f'<div class="row"><span>Third {i}</span><b>{g:+.3f}</b></div>' for i, g in enumerate(thirds, 1))
speeds = "".join(
    f'<div class="row"><span>{name}</span><b style="color:{colour}">{max(r[key + "_speed"]):.0f} / '
    f'{min(r[key + "_speed"]):.0f}</b></div>' for key, name, colour in (("ref", ref, WHITE), ("cmp", cmp, RED)))
messages = "".join(
    f'<div class="msg"><b>{n}. {s["start"]:.0f} to {s["end"]:.0f} m, +{s["lost"]:.3f} s</b><br>'
    f'<span class="sub">{s["note"]}</span></div>' for n, s in enumerate(r["sections"], 1)) or "No major losses."

ui.load_css("dash")
ui.show('<div class="grid">'
        + card(ref, big(f"{r['ref_time']:.3f}", "seconds"))
        + card(cmp, big(f"{r['cmp_time']:.3f}", "seconds"))
        + card("Gap", big(f"{gap:+.3f}", f"{cmp} against {ref}", "#FF4B44"))
        + card("Gap by equal thirds", rows)
        + card("Top / slowest, km/h", speeds)
        + card("Full throttle", rings("throttle", 98))
        + card("On brakes", rings("brake", 10))
        + card(f"Where {cmp} loses", messages)
        + "</div>")

pos = track_position()
if pos:
    px, py = pos
else:  # invented outline so the replay can be shown without position data
    a = 2 * np.pi * x / x[-1]
    px = 100 * np.cos(a) + 28 * np.cos(2 * a)
    py = 58 * np.sin(a) + 14 * np.sin(3 * a)

def smooth(v, window=21):
    """Round off the straight joins between position samples (the lap is a closed loop)."""
    kernel = np.hanning(window)
    kernel /= kernel.sum()
    for _ in range(2):
        padded = np.concatenate([v[-window:], v, v[:window]])
        v = np.convolve(padded, kernel, mode="same")[window:-window]
    return v


px, py = smooth(px), smooth(py)
def field() -> list:
    """Every loaded driver: name, team, colour and distance against time."""
    csv = st.session_state.get("csv")
    laps = pd.read_csv(io.BytesIO(csv)) if csv else None
    out = []
    if laps is not None and "colour" in laps:
        for number, lap in laps.groupby("lap"):
            speed = lap["speed"].rolling(2, min_periods=1).mean() / 3.6
            dist = (lap["time"].diff().fillna(0) * speed).cumsum()
            out.append(dict(name=found.get(str(number), f"Lap {number}"), team=lap["team"].iloc[0],
                            colour=lap["colour"].iloc[0], t=lap["time"].to_numpy(),
                            d=(dist * x[-1] / dist.iloc[-1]).to_numpy(), speed=lap["speed"].to_numpy()))
    else:
        for key, name, colour in (("ref", ref, WHITE), ("cmp", cmp, RED)):
            out.append(dict(name=name, team=None, colour=colour, t=np.array(r[f"{key}_time_trace"]),
                            d=x, speed=np.array(r[f"{key}_speed"])))
    return out


drivers = field()
unit = max(np.ptp(px), np.ptp(py)) / 28  # car length in map units


def car_shape(length_along, width_across):
    """A generic open-wheel car seen from above, built from simple boxes."""
    boxes = [(-.50, .50, -.11, .11), (.50, .80, -.05, .05), (.72, .86, -.38, .38),
             (-.70, -.54, -.36, .36), (.20, .48, .18, .40), (.20, .48, -.40, -.18),
             (-.52, -.20, .18, .44), (-.52, -.20, -.44, -.18)]
    xs, ys = [], []
    for a, b, c, d in boxes:
        xs += [a, b, b, a, a, None]
        ys += [c, c, d, d, c, None]
    return xs, ys


def cars(t):
    """Each car on the map, then each car's dot on the speed trace."""
    on_map, labels, on_trace = [], [], []
    for n, car in enumerate(drivers):
        d = np.interp(t, car["t"], car["d"])
        cx, cy = np.interp(d, x, px), np.interp(d, x, py)
        ahead, behind = (d + 25) % x[-1], (d - 25) % x[-1]
        angle = np.arctan2(np.interp(ahead, x, py) - np.interp(behind, x, py),
                           np.interp(ahead, x, px) - np.interp(behind, x, px))
        xs, ys = car_shape(1, 1)
        rx = [None if u is None else cx + unit * (u * np.cos(angle) - v * np.sin(angle)) for u, v in zip(xs, ys)]
        ry = [None if u is None else cy + unit * (u * np.sin(angle) + v * np.cos(angle)) for u, v in zip(xs, ys)]
        on_map.append(go.Scatter(x=rx, y=ry, mode="lines", fill="toself", fillcolor=car["colour"],
                                 line=dict(color="#000", width=1), name=car["name"],
                                 hoverinfo="name", showlegend=False, xaxis="x", yaxis="y"))
        labels.append(go.Scatter(x=[cx], y=[cy + unit * (1.3 + 1.1 * n)], mode="text",
                                 text=[f"<b>{car['name']}</b>"], textfont=dict(color=car["colour"], size=14),
                                 showlegend=False, hoverinfo="skip", xaxis="x", yaxis="y"))
        on_trace.append(go.Scatter(x=[d], y=[np.interp(t, car["t"], car["speed"])], mode="markers",
                                   marker=dict(size=13, color=car["colour"], line=dict(color="#000", width=2)),
                                   showlegend=False, hoverinfo="skip", xaxis="x2", yaxis="y2"))
    return on_map + labels + on_trace


fig = make_subplots(rows=1, cols=2, column_widths=[0.48, 0.52], horizontal_spacing=0.06)


def road(xs, ys, colour, width):
    fig.add_scatter(x=xs, y=ys, mode="lines", showlegend=False, hoverinfo="skip",
                    line=dict(color=colour, width=width, shape="spline", smoothing=0.8), row=1, col=1)


loop_x, loop_y = np.append(px, px[0]), np.append(py, py[0])
road(loop_x, loop_y, "#8B8F98", 16)  # kerb edge
road(loop_x, loop_y, "#2B2E36", 12)  # tarmac
fig.add_scatter(x=[px[0]], y=[py[0]], mode="markers", showlegend=False, hovertext="Start and finish",
                hoverinfo="text", marker=dict(symbol="line-ew", size=24, line=dict(color=WHITE, width=4)),
                row=1, col=1)
for i, s in enumerate(r["sections"], 1):
    k = int(np.abs(x - (s["start"] + s["end"]) / 2).argmin())
    fig.add_annotation(x=px[k], y=py[k], text=f"<b>{i}</b>", showarrow=True, arrowcolor=WHITE,
                       ax=40, ay=-32, font=dict(color=WHITE, size=16), row=1, col=1)
for car in drivers:
    fig.add_scatter(x=car["d"], y=car["speed"], mode="lines", showlegend=False, name=car["name"],
                    line=dict(color=car["colour"], width=1.5), row=1, col=2)

first = len(fig.data)
for trace in cars(0):
    fig.add_trace(trace, row=1, col=1 if trace.xaxis == "x" else 2)
moments = np.linspace(0, max(car["t"][-1] for car in drivers), 150)
fig.frames = [go.Frame(name=f"{t:.1f}", data=cars(t), traces=list(range(first, first + 3 * len(drivers))))
              for t in moments]
step = int(1000 * moments[1])
play = dict(frame=dict(duration=step, redraw=False), transition=dict(duration=step, easing="linear"),
            fromcurrent=True, mode="immediate")
stop = dict(frame=dict(duration=0, redraw=False), transition=dict(duration=0), mode="immediate")
fig.update_layout(
    height=520, paper_bgcolor="#0C0D10", plot_bgcolor="#0C0D10",
    font=dict(color="#8B8F98", family="Titillium Web"), margin=dict(l=55, r=10, t=10, b=10),
    updatemenus=[dict(type="buttons", direction="left", showactive=False, x=0, y=-0.06, xanchor="left",
                      yanchor="top", bgcolor=RED, font=dict(color=WHITE), buttons=[
                          dict(label="Replay lap", method="animate", args=[None, play]),
                          dict(label="Pause", method="animate", args=[[None], stop])])],
    sliders=[dict(x=0.17, len=0.83, y=-0.045, currentvalue=dict(visible=False),
                  font=dict(color="rgba(0,0,0,0)"),
                  steps=[dict(method="animate", label=f.name, args=[[f.name], stop]) for f in fig.frames])])
fig.update_xaxes(visible=False, row=1, col=1)
fig.update_yaxes(visible=False, scaleanchor="x", scaleratio=1, row=1, col=1)
fig.update_xaxes(title="Distance (m)", gridcolor="#24262C", row=1, col=2)
fig.update_yaxes(title="Speed (km/h)", gridcolor="#24262C", row=1, col=2)
ui.show('<div style="display:flex;flex-wrap:wrap;gap:8px;margin:12px 0">' + "".join(
    f'<div style="border-left:6px solid {c["colour"]};background:#16181D;padding:6px 16px">'
    f'<b style="font-size:20px">{c["name"]}</b>'
    f'<div style="color:#8B8F98;font-size:13px">{c["team"] or "Demo car"}</div></div>' for c in drivers) + "</div>")
st.plotly_chart(fig, theme=None, config={"displayModeBar": False})
st.caption("Each car replays its own fastest lap from the same start, so this is a comparison, "
           "not their positions on track at one moment."
           + ("" if pos else " The track outline is invented, as this session has no position data."))


def action(note: str) -> str:
    text = note.lower()
    if "earlier" in text:
        return "Try braking later, a few metres at a time."
    if "throttle" in text:
        return "Work on getting back to full throttle sooner."
    if "minimum speed" in text:
        return "Try carrying more speed through the slowest point."
    return "Compare the line and speed through this section."


st.subheader(f"Next run plan for {cmp}")
columns = st.columns(max(len(r["sections"]), 1))
for i, (column, s) in enumerate(zip(columns, r["sections"]), 1):
    column.markdown(f"**{i}. {s['start']:.0f} to {s['end']:.0f} m, {s['lost']:.3f} s**  \n"
                    f"Seen: {s['note'].lower()}.  \n{action(s['note'])}")
st.caption("A driving plan from two laps, not a pit stop strategy. Section figures are estimates.")