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
        p["fill"] = [56, 189, 248, 20] if home else [30, 41, 59, 90]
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


PALETTE = {"Вінницький": [56, 189, 248], "Гайсинський": [167, 139, 250], "Жмеринський": [45, 212, 191],
           "Могилів-Подільський": [244, 114, 182], "Тульчинський": [129, 140, 248], "Хмільницький": [96, 165, 250]}


def text(data, size, color, offset):
    return pdk.Layer("TextLayer", data, get_position="[lon, lat]", get_text="label", get_size=size,
                     get_color=color, get_pixel_offset=offset, character_set=pdk.types.String("auto"),
                     font_weight=700, outline_width=3, outline_color=[11, 15, 23, 255],
                     font_settings={"sdf": True})


def draw(rows, points, hub):
    style = st.segmented_control("Вигляд карти", ["⚡ Енергомережа", "🏔 3D-райони", "🇺🇦 Уся Україна"],
                                 default="⚡ Енергомережа") or "⚡ Енергомережа"
    whole, solid = "Україна" in style, "3D" in style
    borders, names = oblasts()
    raions, raion_names, centers, summary = raion_layers(rows)
    for f in raions["features"]:
        name, states = f["properties"]["name"], next(x for x in summary if x["Район"] == f["properties"]["name"])
        base = [248, 113, 113] if states["Аварія"] else [251, 191, 36] if states["Увага"] else PALETTE[name]
        f["properties"]["fill"] = base + [150 if solid else 55]
        f["properties"]["line"] = base + [255]
        f["properties"]["height"] = 3000 + states["Дільниць"] * 2500
    focus = "Уся область"
    if not whole:
        focus = st.selectbox("Наблизити район", ["Уся область"] + sorted(centers))

    home = next(u for u in rows if u["name"] == hub)
    start = [home["lon"], home["lat"]]
    grid = [{"from": start, "to": [u["lon"], u["lat"]],
             "color": [251, 191, 36, 255] if u["brigade"] else [34, 211, 238, 110],
             "width": 5 if u["brigade"] else 1.5} for u in rows if u["name"] != hub]
    layers = [
        pdk.Layer("GeoJsonLayer", borders, stroked=True, filled=True, get_fill_color="properties.fill",
                  get_line_color="properties.line", line_width_min_pixels=1),
        pdk.Layer("GeoJsonLayer", raions, stroked=True, filled=True, extruded=solid, wireframe=solid,
                  get_elevation="properties.height", get_fill_color="properties.fill",
                  get_line_color="properties.line", line_width_min_pixels=2),
    ]
    if solid:
        columns = [{**p, "height": 42000 if p["name"] == hub else 28000} for p in points]
        layers.append(pdk.Layer("ColumnLayer", columns, get_position="[lon, lat]", get_elevation="height",
                                get_fill_color="color", radius=2600, disk_resolution=6, extruded=True,
                                pickable=True))
    else:
        layers.append(pdk.Layer("ArcLayer", grid, get_source_position="from", get_target_position="to",
                                get_source_color=[251, 191, 36, 220], get_target_color="color",
                                get_width="width", get_height=0.35))
        for scale, alpha in [(2.8, 25), (1.7, 60)]:
            layers.append(pdk.Layer("ScatterplotLayer", points, get_position="[lon, lat]",
                                    get_radius=f"size * {scale}", radius_min_pixels=3,
                                    get_fill_color=f"[color[0], color[1], color[2], {alpha}]"))
        layers.append(pdk.Layer("ScatterplotLayer", points, get_position="[lon, lat]", get_radius="size * 0.7",
                                get_fill_color="color", stroked=True, get_line_color=[255, 255, 255],
                                line_width_min_pixels=2, radius_min_pixels=3, pickable=True))
    if whole:
        layers.append(text(names, 12, [203, 213, 225], [0, 0]))
    elif not solid:
        layers.append(text(raion_names, 18, [186, 230, 253, 210], [0, 30]))
        layers.append(text(points, 14, [255, 255, 255], [0, -20]))

    if whole:
        camera = pdk.ViewState(latitude=48.4, longitude=31.3, zoom=4.9)
    else:
        lat, lon = centers.get(focus, (48.9, 28.65))
        camera = pdk.ViewState(latitude=lat, longitude=lon, zoom=8.4 if focus in centers else 7.3,
                               pitch=50 if solid else 35, bearing=-15 if solid else 0)
    st.pydeck_chart(pdk.Deck(
        map_style="https://basemaps.cartocdn.com/gl/dark-matter-nolabels-gl-style/style.json",
        initial_view_state=camera, layers=layers,
        tooltip={"text": "{name}\n{type}\nСтатус: {status}"}), height=640, key=f"map_{style}_{focus}")

    chips = "".join(f'<span><b style="color:rgb{tuple(c)}">■</b> {n}</span>' for n, c in PALETTE.items())
    st.html('<div style="display:flex;gap:16px;flex-wrap:wrap;color:#cbd5e1;font-size:13px">' + chips +
            '<span><b style="color:#34d399">●</b> Норма</span><span><b style="color:#fbbf24">●</b> Увага</span>'
            '<span><b style="color:#f87171">●</b> Аварія</span></div>'
            '<div style="color:#94a3b8;font-size:12px;margin-top:6px">Дуги від Шаргорода умовні, це не схема '
            'реальних ліній. Жовта дуга: виїзд бригади. Межі областей: © учасники OpenStreetMap. '
            'Райони: S. Matuszak, CC BY 4.0.</div>')
    tables.table(summary)
