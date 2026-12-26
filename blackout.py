"""Штаб блекауту: критичні споживачі, резервне живлення, генератори."""
from html import escape

import pandas as pd
import streamlit as st

import logic as L
import tables

RAIONS = ["Вінницький", "Гайсинський", "Жмеринський", "Могилів-Подільський", "Тульчинський", "Хмільницький"]
KINDS = {"Лікарня": "🏥", "Водоканал": "🚰", "Котельня": "🔥", "Зв’язок": "📡", "Пункт незламності": "⛺"}


def consumers():
    # вигадані об’єкти: не вносьте справжні дані у публічний застосунок
    return L.db().setdefault("consumers", [
        {"name": f"{kind} {tag} (демо)", "kind": kind, "raion": raion, "priority": pr, "hours": h, "kw": kw}
        for kind, tag, raion, pr, h, kw in [
            ("Лікарня", "А", "Жмеринський", 1, 8, 90), ("Водоканал", "Б", "Вінницький", 1, 4, 160),
            ("Котельня", "В", "Хмільницький", 2, 2, 75), ("Зв’язок", "Г", "Гайсинський", 2, 6, 15),
            ("Лікарня", "Д", "Тульчинський", 1, 12, 60), ("Пункт незламності", "Е", "Могилів-Подільський", 3, 3, 10)]])


def state(left):
    return "Аварія" if left <= 0 else "Увага" if left <= 3 else "Норма"


def cards(rows, hours, powered):
    html = ""
    for c in rows:
        gen = c["name"] in powered
        left = c["hours"] - hours
        color = "#38bdf8" if gen else {"Норма": "#34d399", "Увага": "#fbbf24", "Аварія": "#f87171"}[state(left)]
        fill = 100 if gen else max(0, round(left / c["hours"] * 100))
        note = "Живить генератор" if gen else f"Резерву ще {left} год" if left > 0 else f"Без живлення {-left} год"
        html += (f'<div style="background:#111827;border:1px solid {color}66;border-radius:16px;padding:14px;color:#f1f5f9">'
                 f'<div style="font-size:26px">{KINDS[c["kind"]]}</div><b>{escape(c["name"])}</b>'
                 f'<div style="color:#94a3b8;font-size:13px">{c["raion"]} р-н, пріоритет {c["priority"]}</div>'
                 f'<div style="height:12px;border:1px solid #334155;border-radius:6px;margin:10px 0 6px">'
                 f'<div style="height:100%;width:{fill}%;background:{color};border-radius:6px"></div></div>'
                 f'<span style="color:{color};font-size:13px">{note}</span></div>')
    st.html(f'<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:12px">{html}</div>')


def incident(c, hours):
    L.add_incident(f"Знеструмлення: {c['name']}", f"{c['raion']} р-н", "Critical" if c["priority"] == 1 else "High",
                   "—", f"Сценарій блекауту {hours} год: резерв живлення вичерпано.",
                   ["Зв’язатися зі споживачем", "Доставити генератор", "Підтвердити відновлення живлення"],
                   L.actor(), "Створено зі штабу блекауту")
    st.toast("Інцидент створено", icon="⚠️")


def screen():
    rows = consumers()
    st.caption("Навчальний сценарій на вигаданих об’єктах: хто скільки протримається без зовнішнього живлення.")
    a, b, c = st.columns(3)
    hours = a.slider("Тривалість знеструмлення, год", 0, 24, 5)
    count = b.number_input("Мобільних генераторів", 0, 20, 2)
    power = c.select_slider("Потужність генератора, кВт", [20, 50, 100, 200], 100)

    # спершу найвищий пріоритет, далі той, у кого резерв закінчиться раніше
    queue = sorted((x for x in rows if x["hours"] - hours <= 3), key=lambda x: (x["priority"], x["hours"]))
    chosen = [x for x in queue if x["kw"] <= power][:count]
    powered = {x["name"] for x in chosen}
    dark = [x for x in rows if x["hours"] <= hours and x["name"] not in powered]

    a, b, c = st.columns(3)
    a.metric("Під генераторами", len(powered), border=True)
    b.metric("Без живлення", len(dark), border=True)
    fuel = sum(x["kw"] for x in chosen) * 0.27 * 12
    c.metric("Пального на 12 год, л", round(fuel), border=True)
    st.caption("Пальне: орієнтовно 0,27 л на кВт·год за навантаження споживача. Уточнюйте за паспортом генератора.")
    cards(sorted(rows, key=lambda x: (x["priority"], x["hours"])), hours, powered)

    st.subheader("Черга допомоги")
    plan = [{"Черга": n, "Об’єкт": x["name"], "Район": x["raion"], "Потреба, кВт": x["kw"],
             "Стан": state(x["hours"] - hours),
             "Рішення": "Направити генератор" if x["name"] in powered else
                        "Потрібен потужніший" if x["kw"] > power else "Генераторів бракує"}
            for n, x in enumerate(queue, 1)]
    tables.table(plan)
    if plan:
        st.download_button("⬇ План виїздів (CSV)", pd.DataFrame(plan).to_csv(index=False).encode("utf-8-sig"),
                           "plan.csv", "text/csv")
    if dark:
        pick = st.selectbox("Об’єкт без живлення", range(len(dark)), format_func=lambda i: dark[i]["name"])
        st.button("Створити інцидент", on_click=incident, args=(dark[pick], hours))

    with st.expander("➕ Додати об’єкт"), st.form("new_consumer", clear_on_submit=True):
        name = st.text_input("Назва (без реальних адрес)")
        kind = st.selectbox("Тип", list(KINDS))
        raion = st.selectbox("Район", RAIONS)
        a, b, c = st.columns(3)
        priority = a.number_input("Пріоритет (1 найвищий)", 1, 3, 2)
        reserve = b.number_input("Резерв, год", 1, 72, 4)
        kw = c.number_input("Навантаження, кВт", 1, 1000, 30)
        if st.form_submit_button("Зберегти") and name.strip():
            rows.append({"name": name.strip(), "kind": kind, "raion": raion, "priority": priority,
                         "hours": reserve, "kw": kw})
            st.rerun()
