"""Карта: області України, дільниці, виїзди бригад."""
import json
from pathlib import Path

import pydeck as pdk
import streamlit as st

import tables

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


@st.cache_data
def raion_data():
    return json.loads(Path(__file__).with_name("raions.geojson").read_text(encoding="utf-8"))


def inside(lon, lat, ring):
    hit = False
    for (x1, y1), (x2, y2) in zip(ring, ring[1:] + ring[:1]):
        if (y1 > lat) != (y2 > lat) and lon < (x2 - x1) * (lat - y1) / (y2 - y1) + x1:
            hit = not hit
    return hit


def raion_of(lon, lat):
    for f in raion_data()["features"]:
        if any(inside(lon, lat, poly[0]) for poly in f["geometry"]["coordinates"]):
            return f["properties"]["name"]
    return "—"


def raion_layers(rows):
    """Межі районів із заливкою за найгіршим станом дільниць, підписи та зведення."""
    data, labels, summary, centers = raion_data(), [], [], {}
    for f in data["features"]:
        name = f["properties"]["name"]
        units = [u for u in rows if raion_of(u["lon"], u["lat"]) == name]
        states = [u["status"] for u in units]
        f["properties"]["fill"] = ([248, 113, 113, 80] if "Аварія" in states else
                                   [251, 191, 36, 65] if "Увага" in states else [56, 189, 248, 28])
        outer = max((poly[0] for poly in f["geometry"]["coordinates"]), key=len)
        xs, ys = zip(*outer)
        lon, lat = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
        centers[name] = (lat, lon)
        labels.append({"label": f"{name} р-н", "lon": lon, "lat": lat})
        summary.append({"Район": name, "Дільниць": len(units), "Увага": states.count("Увага"),
                        "Аварія": states.count("Аварія"), "Бригад на виїзді": sum(u["brigade"] for u in units)})
    return data, labels, centers, summary


def text(data, size, color, offset):
    return pdk.Layer("TextLayer", data, get_position="[lon, lat]", get_text="label", get_size=size,
                     get_color=color, get_pixel_offset=offset, character_set="auto")


def draw(rows, points, hub):
    view = st.segmented_control("Масштаб", ["Вінницька область", "Уся Україна"],
                                default="Вінницька область") or "Вінницька область"
    whole = view == "Уся Україна"
    borders, names = oblasts()
    raions, raion_names, centers, summary = raion_layers(rows)
    left, right = st.columns([2, 3], vertical_alignment="bottom")
    focus = left.selectbox("Наблизити район", ["Уся область"] + sorted(centers), disabled=whole)
    parts = right.pills("Шари", ["Райони", "Назви районів", "Дільниці"], selection_mode="multi",
                        default=["Райони", "Назви районів", "Дільниці"])
    home = next(u for u in rows if u["name"] == hub)
    trips = [{"from": [home["lon"], home["lat"]], "to": [u["lon"], u["lat"]]}
             for u in rows if u["brigade"]]
    layers = [
        pdk.Layer("GeoJsonLayer", borders, stroked=True, filled=True,
                  get_fill_color="properties.fill", get_line_color="properties.line",
                  line_width_min_pixels=1.2),
        pdk.Layer("GeoJsonLayer", raions, visible="Райони" in parts, stroked=True, filled=True,
                  get_fill_color="properties.fill", get_line_color=[125, 211, 252, 220],
                  line_width_min_pixels=1.5),
        pdk.Layer("ArcLayer", trips, get_source_position="from", get_target_position="to",
                  get_source_color=[56, 189, 248], get_target_color=[251, 191, 36], get_width=3),
        pdk.Layer("ScatterplotLayer", points, get_position="[lon, lat]", get_radius="size * 2",
                  get_fill_color="[color[0], color[1], color[2], 50]", radius_min_pixels=4 if whole else 9),
        pdk.Layer("ScatterplotLayer", points, get_position="[lon, lat]", get_radius="size",
                  get_fill_color="color", stroked=True, get_line_color=[241, 245, 249],
                  line_width_min_pixels=1, radius_min_pixels=2 if whole else 5, pickable=True),
    ]
    if whole:
        layers.append(text(names, 12, [148, 163, 184], [0, 0]))
    else:
        if "Назви районів" in parts:
            layers.append(text(raion_names, 17, [125, 211, 252, 230], [0, 26]))
        if "Дільниці" in parts:
            layers.append(text(points, 13, [241, 245, 249], [0, -18]))
    camera = (pdk.ViewState(latitude=48.4, longitude=31.3, zoom=4.9) if whole
              else pdk.ViewState(latitude=48.95, longitude=28.6, zoom=7.3, pitch=20))
    if not whole and focus in centers:
        camera = pdk.ViewState(latitude=centers[focus][0], longitude=centers[focus][1], zoom=8.4)
    st.pydeck_chart(pdk.Deck(
        map_style="https://basemaps.cartocdn.com/gl/dark-matter-nolabels-gl-style/style.json",
        initial_view_state=camera, layers=layers,
        tooltip={"text": "{name}\n{type}\nСтатус: {status}"}), height=600, key=f"map_{view}_{focus}")
    st.html('<div style="display:flex;gap:18px;flex-wrap:wrap;color:#cbd5e1;font-size:13px">'
            '<span><b style="color:#34d399">●</b> Норма</span><span><b style="color:#fbbf24">●</b> Увага</span>'
            '<span><b style="color:#f87171">●</b> Аварія</span><span><b style="color:#38bdf8">⌒</b> Виїзд бригади</span>'
            '<span>Межі областей: © учасники OpenStreetMap. Райони: S. Matuszak, CC BY 4.0</span></div>')
    tables.table(summary)
