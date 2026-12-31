from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parent.parent


def html(name: str, **values) -> str:
    text = (ROOT / "templates" / f"{name}.html").read_text(encoding="utf-8")
    return text.format(**values) if values else text


def show(markup: str):
    st.markdown(markup, unsafe_allow_html=True)


def load_css(name: str = "main"):
    show(f"<style>{(ROOT / 'styles' / f'{name}.css').read_text(encoding='utf-8')}</style>")


def stats(r: dict):
    show(html("stats", gap=r["cmp_time"] - r["ref_time"],
              **{k: r[k] for k in ("ref", "cmp", "ref_time", "cmp_time")}))