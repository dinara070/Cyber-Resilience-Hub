import streamlit as st

import arena
import blackout
import extras
import logic as L
import map_page
import press
import more
import plus
import training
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
[ui.overview, views.assets, views.telemetry, views.incidents, views.grc, views.radar,
 map_page.map_screen, training.screen,
 more.vulnerabilities, more.works, more.analytics, blackout.screen, press.screen, arena.screen][index]()
if page != "Навчання" and index < len(plus.SCREENS):
    plus.SCREENS[index]()
# панель малюється після екрана (коли вибраний інцидент уже відомий), але стоїть над ним
if index < 6:
  with (st.container() if index == 0 else toolbar):
    [extras.overview, extras.assets, extras.telemetry, extras.incidents, extras.grc, extras.radar][index]()
