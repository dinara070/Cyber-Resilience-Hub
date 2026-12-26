"""Єдиний вигляд таблиць із кольоровими мітками."""
from html import escape

import streamlit as st

COLORS = {"#f87171": ["Critical", "Аварія", "Порушено", "Прострочено", "Активний"],
          "#fbbf24": ["High", "Увага", "Попередження", "Скоро спливає", "В роботі", "Оновити сертифікат"],
          "#38bdf8": ["Medium", "Локалізований", "Ізольовано"],
          "#34d399": ["Норма", "Актуально", "У межах", "Закритий"]}
PILL = {word: color for color, words in COLORS.items() for word in words}

CSS = """<style>
.tw{overflow:auto;max-height:460px;border:1px solid #26344d;border-radius:14px;background:#111827}
.tw table{width:100%;border-collapse:collapse;font-size:14px;color:#f1f5f9;margin:0}
.tw th{position:sticky;top:0;background:#10273d;color:#7dd3fc;text-align:left;padding:11px 14px;border:0}
.tw td{padding:10px 14px;border:0;border-top:1px solid #1e293b}
.tw tr:nth-child(even) td{background:#162033}
.tw tr:hover td{background:#1b2a44}
.pill{padding:2px 10px;border-radius:20px;border:1px solid;font-size:12px;font-weight:700;white-space:nowrap}
</style>"""


def cell(value):
    text = escape(str(value))
    color = PILL.get(str(value))
    if color:
        return f'<span class="pill" style="color:{color};border-color:{color}66;background:{color}1f">{text}</span>'
    return text


def table(rows):
    rows = list(rows)
    if not rows:
        st.info("Немає записів")
        return
    head = "".join(f"<th>{escape(str(k))}</th>" for k in rows[0])
    body = "".join("<tr>" + "".join(f"<td>{cell(v)}</td>" for v in r.values()) + "</tr>" for r in rows)
    st.html(f'{CSS}<div class="tw"><table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>')
