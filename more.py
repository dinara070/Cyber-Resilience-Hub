"""Нові розділи: вразливості, планові роботи, SLA та журнал."""
import json
from datetime import datetime, time, timedelta

import pandas as pd
import streamlit as st

import logic as L

WEIGHT = {"Критична": 3, "Висока": 2, "Середня": 1}
BASE = {"Critical": 4, "High": 3, "Medium": 2, "Low": 1}
STATES = ["Відкрита", "В роботі", "Усунена"]
SLA_MIN = {"Critical": 60, "High": 240, "Medium": 480, "Low": 1440}  # демо-норми


def seeded(key, rows):
    return L.db().setdefault(key, rows)


def asset_names():
    return {a["id"]: a["name"] for a in L.db()["assets"]}


def download(rows, name):
    st.download_button("⬇ CSV", pd.DataFrame(rows).to_csv(index=False).encode("utf-8-sig"),
                       name, "text/csv")


# ---------- Вразливості ----------
def vulns():
    return seeded("vulns", [
        {"id": f"DEMO-V-{n}", "asset": a, "title": t, "severity": s, "status": "Відкрита"}
        for n, (a, t, s) in enumerate([
            ("AST-02", "Застаріла прошивка шлюзу обліку", "High"),
            ("AST-06", "Відкритий адмін-інтерфейс VPN", "Critical"),
            ("AST-04", "Немає обмеження частоти запитів API", "Medium"),
            ("AST-03", "Старий протокол NTLM дозволений", "High"),
            ("AST-05", "Спільний сервісний обліковий запис", "Medium")], 1)])


def set_vuln(v, key):
    v["status"] = st.session_state[key]


def vuln_incident(v):
    iid = L.add_incident(f"Усунення вразливості: {v['title']}", "Управління ІТ", v["severity"],
                         v["asset"], f"Створено з реєстру вразливостей ({v['id']}).",
                         ["Оцінити вплив", "Погодити вікно робіт", "Усунути та перевірити"],
                         L.actor(), f"Створено з {v['id']}")
    v["status"], v["incident"] = "В роботі", iid
    st.toast(f"Створено {iid}")


def vulnerabilities():
    rows, assets = vulns(), {a["id"]: a for a in L.db()["assets"]}

    def score(v):
        return BASE[v["severity"]] * WEIGHT[assets[v["asset"]]["criticality"]]

    open_rows = [v for v in rows if v["status"] != "Усунена"]
    a, b, c = st.columns(3)
    a.metric("Не усунено", len(open_rows), border=True)
    b.metric("Пріоритетні (бал 9+)", sum(score(v) >= 9 for v in open_rows), border=True)
    c.metric("Усунено", len(rows) - len(open_rows), border=True)
    st.caption("Пріоритет = серйозність вразливості × критичність активу (максимум 12).")

    for v in sorted(rows, key=score, reverse=True):
        with st.container(border=True):
            info, state, act = st.columns([5, 2, 2], vertical_alignment="center")
            info.markdown(f"**{v['title']}**")
            info.caption(f"{v['id']}, {assets[v['asset']]['name']}. {v['severity']}, бал {score(v)}")
            key = f"v_{v['id']}_{v['status']}"
            state.selectbox("Статус", STATES, index=STATES.index(v["status"]), key=key,
                            on_change=set_vuln, args=(v, key))
            if v.get("incident"):
                act.write(v["incident"])
            elif v["status"] != "Усунена":
                act.button("Створити інцидент", key=f"vi_{v['id']}", on_click=vuln_incident, args=(v,))

    with st.form("new_vuln", clear_on_submit=True):
        title = st.text_input("Нова вразливість")
        names = asset_names()
        asset = st.selectbox("Актив", list(names), format_func=names.get)
        sev = st.selectbox("Серйозність", list(BASE))
        if st.form_submit_button("Додати") and title.strip():
            rows.append({"id": f"DEMO-V-{len(rows) + 1}", "asset": asset, "title": title.strip(),
                         "severity": sev, "status": "Відкрита"})
            st.rerun()
    download(rows, "vulnerabilities.csv")


# ---------- Планові роботи ----------
def works_rows():
    return seeded("works", [
        {"asset": "AST-03", "start": "13:00", "end": "13:45", "note": "Оновлення групових політик"},
        {"asset": "AST-05", "start": "15:00", "end": "17:00", "note": "Перевірка каналу телеметрії"}])


def works():
    rows, names = works_rows(), asset_names()
    st.caption(f"Звірка подій телеметрії з вікнами робіт за {L.TODAY}.")
    st.dataframe([{"Актив": names[w["asset"]], "Початок": w["start"], "Кінець": w["end"],
                   "Роботи": w["note"]} for w in rows], hide_index=True, width="stretch")
    with st.form("new_work", clear_on_submit=True):
        asset = st.selectbox("Актив", list(names), format_func=names.get)
        a, b = st.columns(2)
        start = a.time_input("Початок", time(9, 0))
        end = b.time_input("Кінець", time(11, 0))
        note = st.text_input("Опис робіт")
        if st.form_submit_button("Запланувати"):
            if end <= start or not note.strip():
                st.error("Вкажіть опис і час завершення, пізніший за початок.")
            else:
                rows.append({"asset": asset, "start": f"{start:%H:%M}", "end": f"{end:%H:%M}",
                             "note": note.strip()})
                st.rerun()

    st.subheader("Кореляція подій")
    result = []
    for e in L.db()["events"]:
        match = next((w for w in rows if names[w["asset"]] == e["source"]
                      and w["start"] <= e["time"][:5] <= w["end"]), None)
        result.append({"Подія": e["id"], "Час": e["time"], "Джерело": e["source"],
                       "Рівень": e["severity"],
                       "Висновок": f"У вікні: {match['note']}" if match else "Поза вікном робіт"})
    st.dataframe(result, hide_index=True, width="stretch")
    st.caption("Збіг із вікном робіт не виключає атаку: підтвердьте дії з виконавцем.")
    download(result, "correlation.csv")


# ---------- SLA, журнал, резервна копія ----------
def restore(data):
    st.session_state.db = data
    st.session_state.selected = data["incidents"][0]["id"]
    st.toast("Стан відновлено")


def valid(data):
    base = ("roles", "assets", "events", "incidents", "evidence",
            "phishingDomains", "exposedServices", "leaksCount")
    return (isinstance(data, dict) and all(k in data for k in base)
            and bool(data["incidents"]) and bool(data["events"]))


def analytics():
    incidents = L.db()["incidents"]
    stamp = lambda i: datetime.strptime(i["createdAt"], "%d.%m.%Y %H:%M")
    shift = st.slider("Перемотати демо-час уперед, хв", 0, 1440, 30, 15)
    ref = max(map(stamp, incidents)) + timedelta(minutes=shift)
    st.caption(f"Розрахунковий час: {ref:%d.%m.%Y %H:%M}. Норми SLA демонстраційні.")
    sla = []
    for i in incidents:
        if i["status"] != "Активний":
            continue
        left = SLA_MIN[i["severity"]] - int((ref - stamp(i)).total_seconds() // 60)
        sla.append({"Інцидент": i["id"], "Рівень": i["severity"], "Залишок, хв": left,
                    "SLA": "Порушено" if left < 0 else "У межах"})
    a, b = st.columns(2)
    a.metric("Активні інциденти", len(sla), border=True)
    b.metric("Порушено SLA", sum(x["SLA"] == "Порушено" for x in sla), border=True)
    st.dataframe(sla, hide_index=True, width="stretch")

    st.subheader("Єдиний журнал рішень")
    query = st.text_input("Пошук у журналі").strip().lower()
    log = [{"Інцидент": i["id"], "Час": x["time"], "Хто": x["actor"], "Дія": x["action"]}
           for i in incidents for x in i["log"]]
    log = [r for r in log if query in " ".join(r.values()).lower()]
    st.dataframe(log, hide_index=True, width="stretch")
    download(log, "journal.csv")

    st.subheader("Резервна копія сесії")
    st.download_button("⬇ Зберегти стан (JSON)", json.dumps(L.db(), ensure_ascii=False, indent=2),
                       "voe_state.json", "application/json")
    file = st.file_uploader("Відновити зі збереженого файлу", type="json")
    if file:
        try:
            data = json.loads(file.getvalue().decode("utf-8-sig"))
        except ValueError:
            data = None
        if valid(data):
            st.button("Відновити стан", on_click=restore, args=(data,))
        else:
            st.error("Це не файл стану КіберЩита. Виберіть JSON, збережений кнопкою вище.")
