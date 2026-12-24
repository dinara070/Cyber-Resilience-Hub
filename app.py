import streamlit as st

import extras
import logic as L
import ui
import views

st.set_page_config(page_title="ВОЕ КіберЩит", page_icon="🛡️", layout="wide")
L.init_state()
ui.header()
page = ui.nav()
index = L.PAGES.index(page)

if index:
    st.subheader(page)
toolbar = st.container()
[ui.overview, views.assets, views.telemetry, views.incidents, views.grc, views.radar][index]()
# панель малюється після екрана (коли вибраний інцидент уже відомий), але стоїть над ним
with (st.container() if index == 0 else toolbar):
    [extras.overview, extras.assets, extras.telemetry, extras.incidents, extras.grc, extras.radar][index]()
