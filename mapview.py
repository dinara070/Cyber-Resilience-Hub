"""Карта: області України, дільниці, виїзди бригад."""
import json
from pathlib import Path

import pydeck as pdk
import streamlit as st

HOME = "Вінницька область"


@st.cache_data
def oblasts():
    data = json.loads(Path(__file__).with_name("ukraine.geojson").read_text(encoding="utf-8"))
    labels = []
    for f in data["features"]:
        p = f["properties"]
        home = p["name"] == HOME
        p["fill"] = [56, 189, 248, 45] if home else [30, 41, 59, 90]
        p["line"] = [56, 189, 248, 255] if home else [100, 116, 139, 170]
        outer = max((poly[0] for poly in f["geometry"]["coordinates"]), key=len)
        xs, ys = zip(*outer)
        labels.append({"label": p["name"].replace(" область", ""),
                       "lon": (min(xs) + max(xs)) / 2, "lat": (min(ys) + max(ys)) / 2})
    return data, labels


def text(data, size, color, offset):
    return pdk.Layer("TextLayer", data, get_position="[lon, lat]", get_text="label", get_size=size,
                     get_color=color, get_pixel_offset=offset, character_set="auto")


def draw(rows, points, hub):
    view = st.segmented_control("Масштаб", ["Вінницька область", "Уся Україна"],
                                default="Вінницька область") or "Вінницька область"
    whole = view == "Уся Україна"
    borders, names = oblasts()
    home = next(u for u in rows if u["name"] == hub)
    trips = [{"from": [home["lon"], home["lat"]], "to": [u["lon"], u["lat"]]}
             for u in rows if u["brigade"]]
    layers = [
        pdk.Layer("GeoJsonLayer", borders, stroked=True, filled=True,
                  get_fill_color="properties.fill", get_line_color="properties.line",
                  line_width_min_pixels=1.2),
        pdk.Layer("ArcLayer", trips, get_source_position="from", get_target_position="to",
                  get_source_color=[56, 189, 248], get_target_color=[251, 191, 36], get_width=3),
        pdk.Layer("ScatterplotLayer", points, get_position="[lon, lat]", get_radius="size * 2",
                  get_fill_color="[color[0], color[1], color[2], 50]", radius_min_pixels=4 if whole else 9),
        pdk.Layer("ScatterplotLayer", points, get_position="[lon, lat]", get_radius="size",
                  get_fill_color="color", stroked=True, get_line_color=[241, 245, 249],
                  line_width_min_pixels=1, radius_min_pixels=2 if whole else 5, pickable=True),
        text(names, 12, [148, 163, 184], [0, 0]) if whole else text(points, 14, [241, 245, 249], [0, -20]),
    ]
    camera = (pdk.ViewState(latitude=48.4, longitude=31.3, zoom=4.9) if whole
              else pdk.ViewState(latitude=48.95, longitude=28.6, zoom=7.3, pitch=30))
    st.pydeck_chart(pdk.Deck(
        map_style="https://basemaps.cartocdn.com/gl/dark-matter-nolabels-gl-style/style.json",
        initial_view_state=camera, layers=layers,
        tooltip={"text": "{name}\n{type}\nСтатус: {status}"}), height=600, key=f"map_{view}")
    st.html('<div style="display:flex;gap:18px;flex-wrap:wrap;color:#cbd5e1;font-size:13px">'
            '<span><b style="color:#34d399">●</b> Норма</span><span><b style="color:#fbbf24">●</b> Увага</span>'
            '<span><b style="color:#f87171">●</b> Аварія</span><span><b style="color:#38bdf8">⌒</b> Виїзд бригади</span>'
            '<span>Межі областей: © учасники OpenStreetMap</span></div>')
