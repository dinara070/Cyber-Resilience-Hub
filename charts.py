"""Графіки в стилі проєкту."""
from collections import Counter

import altair as alt
import pandas as pd
import streamlit as st

import tables


def bar(data):
    """data: список значень для підрахунку або словник {назва: кількість}."""
    counts = data if isinstance(data, dict) else dict(Counter(data).most_common())
    if not counts:
        st.info("Немає даних для графіка")
        return
    frame = pd.DataFrame({"Назва": list(counts), "Кількість": list(counts.values()),
                          "Колір": [tables.PILL.get(k, "#38bdf8") for k in counts]})
    base = alt.Chart(frame).encode(
        y=alt.Y("Назва:N", sort=None, title=None, axis=alt.Axis(labelLimit=280)),
        x=alt.X("Кількість:Q", title=None, axis=alt.Axis(tickMinStep=1, format="d")),
        tooltip=["Назва", "Кількість"])
    bars = base.mark_bar(cornerRadiusEnd=6, size=20).encode(color=alt.Color("Колір:N", scale=None))
    values = base.mark_text(align="left", dx=6, color="#f1f5f9").encode(text="Кількість:Q")
    chart = ((bars + values)
             .properties(height=max(140, 38 * len(frame)), background="#111827", padding={"left": 16, "right": 28, "top": 16, "bottom": 16})
             .configure_view(strokeWidth=0)
             .configure_axis(labelColor="#cbd5e1", gridColor="#1e293b", domainColor="#334155",
                             labelFontSize=13))
    st.altair_chart(chart, theme=None, width="stretch")
