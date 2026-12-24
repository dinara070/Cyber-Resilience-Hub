import streamlit as st

import logic as L
import views

st.set_page_config(page_title="ВОЕ КіберЩит", page_icon="🛡️", layout="wide")
L.init_state()
roles = L.db()["roles"]

with st.sidebar:
    st.title("🛡️ ВОЕ КіберЩит")
    st.caption("АТ «Вінницяобленерго»")
    role = st.selectbox("Роль", list(roles), format_func=lambda k: roles[k]["name"], key="role")
    page = st.radio("Модуль", L.PAGES, key="page")
    m = L.metrics()
    st.metric("Індекс стійкості", f"{m['score']}%")
    st.metric("Активні інциденти", m["active"])
    st.caption("Режим збору OT: пасивний")

st.warning("ДЕМО / СИНТЕТИЧНІ ДАНІ")
st.header(page)
st.caption(f"Фокус ролі: {roles[role]['focus']}")

screens = [views.overview, views.assets, views.telemetry, views.incidents, views.grc, views.radar]
screens[L.PAGES.index(page)]()
