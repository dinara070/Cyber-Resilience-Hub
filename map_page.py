"""Карта Вінницької області та тренажер кібергігієни."""
import math

import pandas as pd
import pydeck as pdk
import streamlit as st

import logic as L

HUB = "Шаргород"
TOWNS = {  # орієнтовні координати центрів міст
    "Шаргород": (48.7397, 28.0817), "Вінниця": (49.2331, 28.4682), "Жмеринка": (49.0391, 28.1086),
    "Бар": (49.0781, 27.6833), "Хмільник": (49.5575, 27.9575), "Козятин": (49.7142, 28.8331),
    "Калинівка": (49.4500, 28.5167), "Немирів": (48.9778, 28.8440), "Гайсин": (48.8094, 29.3903),
    "Тульчин": (48.6744, 28.8464), "Ладижин": (48.6850, 29.2367), "Бершадь": (48.3667, 29.5167),
    "Крижопіль": (48.3833, 28.8667), "Ямпіль": (48.2414, 28.2839), "Могилів-Подільський": (48.4469, 27.7983),
}
RGB = {"Норма": [52, 211, 153], "Увага": [251, 191, 36], "Аварія": [248, 113, 113]}


def units():
    d = L.db()
    if "units" not in d:
        d["units"] = [{"name": n, "type": "Основна дільниця" if n == HUB else "Дільниця (демо)",
                       "lat": lat, "lon": lon, "status": "Норма", "brigade": False}
                      for n, (lat, lon) in TOWNS.items()]
    return d["units"]


def distance(u):
    """Відстань по прямій від Шаргорода, км."""
    lat1, lon1 = map(math.radians, TOWNS[HUB])
    lat2, lon2 = math.radians(u["lat"]), math.radians(u["lon"])
    h = math.sin((lat2 - lat1) / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    return round(12742 * math.asin(math.sqrt(h)))


def update(u, key, value):
    u[key] = value
    st.toast(f"{u['name']}: оновлено")


def incident(u):
    u["status"] = "Аварія"
    iid = L.add_incident(f"Інцидент на дільниці: {u['name']}", u["name"], "High", "—",
                         "Створено з карти області (демо).",
                         ["Зв’язатися з черговим дільниці", "Направити бригаду", "Перевірити канал телеметрії"],
                         L.actor(), "Створено з карти", first_done=False)
    st.toast(f"Створено {iid}", icon="⚠️")


def map_screen():
    rows = units()
    a, b, c, d = st.columns(4)
    a.metric("Дільниць на карті", len(rows), border=True)
    b.metric("Основна дільниця", HUB, border=True)
    c.metric("Потребують уваги", sum(u["status"] != "Норма" for u in rows), border=True)
    d.metric("Бригад на виїзді", sum(u["brigade"] for u in rows), border=True)

    shown = st.multiselect("Фільтр за статусом", list(RGB), default=list(RGB))
    points = [{**u, "color": RGB[u["status"]], "size": 7000 if u["name"] == HUB else 3800,
               "label": f"★ {HUB}" if u["name"] == HUB else u["name"]}
              for u in rows if u["status"] in shown]
    lines = [{"from": [TOWNS[HUB][1], TOWNS[HUB][0]], "to": [u["lon"], u["lat"]]}
             for u in rows if u["brigade"]]
    st.pydeck_chart(pdk.Deck(
        map_style="https://basemaps.cartocdn.com/gl/dark-matter-gl-style/style.json",
        initial_view_state=pdk.ViewState(latitude=48.98, longitude=28.55, zoom=7.4),
        layers=[
            pdk.Layer("LineLayer", lines, get_source_position="from", get_target_position="to",
                      get_color=[56, 189, 248], get_width=3),
            pdk.Layer("ScatterplotLayer", points, get_position="[lon, lat]", get_fill_color="color",
                      get_radius="size", pickable=True),
            pdk.Layer("TextLayer", points, get_position="[lon, lat]", get_text="label", get_size=14,
                      get_color=[241, 245, 249], get_pixel_offset=[0, -18], character_set="auto"),
        ],
        tooltip={"text": "{name}\n{type}\nСтатус: {status}"}), height=560)

    names = [u["name"] for u in rows]
    u = rows[names.index(st.selectbox("Керування дільницею", names))]
    st.markdown(f"**{u['name']}** · {u['type']} · {u['status']} · "
                f"{distance(u)} км по прямій від м. {HUB}")
    cols = st.columns(4)
    cols[0].button("🚐 Повернути бригаду" if u["brigade"] else "🚐 Направити бригаду",
                   on_click=update, args=(u, "brigade", not u["brigade"]), width="stretch")
    cols[1].button("🟡 Увага", on_click=update, args=(u, "status", "Увага"), width="stretch")
    cols[2].button("🟢 Норма", on_click=update, args=(u, "status", "Норма"), width="stretch")
    cols[3].button("⚠️ Створити інцидент", on_click=incident, args=(u,), width="stretch")
    table = pd.DataFrame([{"Дільниця": x["name"], "Тип": x["type"], "Статус": x["status"],
                           "Бригада": "На виїзді" if x["brigade"] else "—",
                           "Км від Шаргорода": distance(x)} for x in rows])
    st.dataframe(table, hide_index=True, width="stretch")
    st.download_button("⬇ Дільниці (CSV)", table.to_csv(index=False).encode("utf-8-sig"),
                       "units.csv", "text/csv")


QUIZ = [
    ("Лист вимагає терміново ввести пароль за посиланням. Ваші дії?",
     ["Ввести пароль", "Повідомити SOC, не переходячи за посиланням", "Переслати колегам"], 1),
    ("Невідома USB-флешка біля АРМ диспетчера. Що робити?",
     ["Передати в ІБ, не підключаючи", "Перевірити вміст на АРМ", "Віднести додому"], 0),
    ("Дзвонить «підтримка» і просить код MFA.",
     ["Назвати код", "Назвати половину коду", "Відмовити та повідомити ІБ"], 2),
]


def training_screen():
    with st.form("quiz"):
        answers = [st.radio(q, options, index=None, key=f"q{n}") for n, (q, options, _) in enumerate(QUIZ)]
        if st.form_submit_button("Перевірити"):
            score = sum(x == options[ok] for x, (_, options, ok) in zip(answers, QUIZ))
            (st.success if score == len(QUIZ) else st.warning)(f"Результат: {score} з {len(QUIZ)}")
            for q, options, ok in QUIZ:
                st.caption(f"{q} Правильно: {options[ok]}")
