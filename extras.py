"""Додаткові кнопки та функції для кожного модуля."""
import json

import pandas as pd
import streamlit as st

import logic as L


def csv(rows):
    return pd.DataFrame(rows).to_csv(index=False).encode("utf-8-sig")


def button(col, text, action, *args):
    col.button(text, on_click=action, args=args, width="stretch")


def reset():
    st.session_state.clear()


def set_all(rows, key, old, new):
    changed = [r for r in rows if old is None or r[key] == old]
    for r in changed:
        r[key] = new
    st.toast(f"Оновлено записів: {len(changed)}")


def overview():
    a, b, c = st.columns(3)
    button(a, "🔄 Скинути демо", reset)
    button(b, "📡 Нова подія", L.random_event)
    c.download_button("⬇ Повний звіт (JSON)", json.dumps(L.db(), ensure_ascii=False, indent=2),
                      "voe_report.json", "application/json", width="stretch")


def assets():
    rows = L.db()["assets"]
    a, b, c = st.columns(3)
    button(a, "⛔ Ізолювати всі з попередженням", set_all, rows, "status", "Попередження", "Ізольовано")
    button(b, "✅ Повернути всі в норму", set_all, rows, "status", None, "Норма")
    c.download_button("⬇ Активи (CSV)", csv(rows), "assets.csv", "text/csv", width="stretch")
    with st.expander("➕ Додати актив"), st.form("new_asset", clear_on_submit=True):
        name = st.text_input("Назва")
        zone = st.selectbox("Зона", sorted({r["zone"] for r in rows}))
        level = st.selectbox("Критичність", ["Критична", "Висока", "Середня"])
        owner = st.text_input("Власник")
        if st.form_submit_button("Зберегти") and name.strip():
            rows.append({"id": f"AST-{len(rows) + 1:02d}", "name": name.strip(), "zone": zone,
                         "criticality": level, "owner": owner or "Не вказано", "firmware": "—",
                         "access": "Не визначено", "status": "Норма", "details": "Додано вручну."})
            st.rerun()


def add_many():
    for _ in range(5):
        L.random_event()


def clear_info():
    d = L.db()
    keep = [e for e in d["events"] if e["severity"] not in ("Info", "Low")]
    d["events"] = keep or d["events"][:1]


def telemetry():
    a, b, c = st.columns(3)
    button(a, "⏩ Згенерувати 5 подій", add_many)
    button(b, "🧹 Прибрати Info/Low", clear_info)
    c.download_button("⬇ Події (CSV)", csv(L.db()["events"]), "events.csv", "text/csv", width="stretch")


def change(inc, key, value, note):
    inc[key] = value
    L.add_log(inc, note)


def complete(inc):
    for step in inc["checklist"]:
        step["done"] = True
    L.add_log(inc, "Усі кроки плейбуку позначено виконаними")


def incidents():
    inc = L.find("incidents", st.session_state.selected)
    a, b, c, d = st.columns(4)
    if inc["status"] == "Активний":
        button(a, "✔ Закрити інцидент", change, inc, "status", "Закритий", "Інцидент закрито")
    else:
        button(a, "↩ Відкрити знову", change, inc, "status", "Активний", "Інцидент відкрито повторно")
    button(b, "☑ Виконати всі кроки", complete, inc)
    button(c, "⬆ Підняти до Critical", change, inc, "severity", "Critical", "Критичність: Critical")
    d.download_button("⬇ Усі інциденти (CSV)", csv(L.db()["incidents"]), "incidents.csv", "text/csv", width="stretch")
    with st.form("new_step", clear_on_submit=True):
        text = st.text_input("Новий крок плейбуку")
        if st.form_submit_button("➕ Додати крок") and text.strip():
            inc["checklist"].append({"text": text.strip(), "done": False})
            st.rerun()


def grc():
    rows = L.db()["evidence"]
    a, b = st.columns(2)
    button(a, "🔁 Актуалізувати прострочені", set_all, rows, "status", "Прострочено", "Актуально")
    b.download_button("⬇ Докази (CSV)", csv(rows), "evidence.csv", "text/csv", width="stretch")
    levels = ["Critical", "High", "Medium", "Low", "Info"]
    counts = [sum(e["severity"] == s for e in L.db()["events"]) for s in levels]
    with st.expander("📊 Аналітика подій"):
        st.bar_chart(pd.DataFrame({"Подій": counts}, index=levels))


def radar():
    d = L.db()
    a, b, c = st.columns(3)
    button(a, "🚫 Заблокувати всі домени", set_all, d["phishingDomains"], "status", "Очікує блокування", "На блокуванні")
    button(b, "🔐 Оновити сертифікати (демо)", set_all, d["exposedServices"], "status", "Оновити сертифікат", "Норма")
    c.download_button("⬇ Домени (CSV)", csv(d["phishingDomains"]), "domains.csv", "text/csv", width="stretch")
    with st.form("new_domain", clear_on_submit=True):
        domain = st.text_input("Повідомити про підозрілий домен")
        if st.form_submit_button("➕ Додати") and domain.strip():
            d["phishingDomains"].insert(0, {
                "domain": domain.strip().replace(".", "[.]").replace("[[.]]", "[.]"),
                "target": "Повідомлення користувача", "detected": L.TODAY,
                "risk": "Середній", "status": "Очікує блокування"})
            st.rerun()
