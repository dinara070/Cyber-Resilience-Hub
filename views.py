"""Шість екранів застосунку."""
import json

import streamlit as st

import logic as L
import tables

SEV = {"Critical": "red", "High": "orange", "Medium": "orange", "Low": "gray", "Info": "gray"}
STATUS = {"Норма": "green", "Актуально": "green", "Попередження": "orange",
          "Скоро спливає": "orange"}


def badge(text, colors=STATUS):
    return f":{colors.get(text, 'red')}-badge[{text}]"


def table(rows, columns):
    tables.table([{title: r[key] for key, title in columns.items()} for r in rows])


def overview():
    d, m = L.db(), L.metrics()
    with st.popover("⚡ Симулювати інцидент"):
        for kind, label in [("askoe", "Аномалія АСКОЕ (Critical)"),
                            ("vpn", "Компрометація VPN (High)"),
                            ("phishing", "Фішинговий двійник (Medium)")]:
            st.button(label, on_click=L.simulate, args=(kind,), width="stretch")
    warn = any(("OT" in a["zone"] or "АСКОЕ" in a["zone"]) and a["status"] != "Норма"
               for a in d["assets"])
    c = st.columns(4)
    c[0].metric("Індекс кіберстійкості", f"{m['score']}%", border=True)
    c[0].progress(m["score"] / 100, text=f"Покриття СУІБ: {m['coverage']}%")
    c[1].metric("Активні інциденти", m["active"], border=True)
    c[1].caption(f"Crit: {m['crit']} · High: {m['high']} · Ізольовано: {m['isolated']}")
    c[2].metric("Сегмент OT/SCADA", "Увага" if warn else "Штатно", border=True)
    c[2].caption("Підстанції 110/35 кВ під пасивним моніторингом")
    c[3].metric("Фішинг: очікує блокування", m["phish"], border=True)
    c[3].caption(f"Згадок про витоки: {d['leaksCount']}")
    st.subheader("Матриця ролей у єдиній системі")
    table(d["roles"].values(), {"name": "Роль", "focus": "Що бачить", "action": "Головна дія"})


def assets():
    rows = L.db()["assets"]
    for col, (key, label) in zip(st.columns(3), [("zone", "Зона"), ("criticality", "Критичність"),
                                                  ("status", "Статус")]):
        options = ["Усі"] + sorted({a[key] for a in L.db()["assets"]})
        choice = col.selectbox(label, options, key=f"f_{key}")
        if choice != "Усі":
            rows = [a for a in rows if a[key] == choice]
    if not rows:
        st.info("Немає активів за фільтром")
        return
    table(rows, {"name": "Актив", "zone": "Зона", "owner": "Власник",
                 "criticality": "Критичність", "firmware": "Версія ПЗ", "status": "Статус"})
    names = {a["id"]: a["name"] for a in rows}
    a = L.find("assets", st.selectbox("Деталі активу", list(names), format_func=names.get))
    with st.container(border=True):
        st.markdown(f"**{a['id']} · {a['name']}** {badge(a['status'])}")
        st.write(a["details"])
        st.caption(f"Власник: {a['owner']} · Доступ: {a['access']} · ПЗ: {a['firmware']}")
        label = "Зняти ізоляцію" if a["status"] == "Ізольовано" else "Ізолювати / в резерв"
        st.button(label, on_click=L.toggle_isolation, args=(a["id"],))


def telemetry():
    level = st.selectbox("Рівень", ["Усі", "Critical", "High", "Medium", "Low", "Info"])
    st.button("+ Згенерувати подію", on_click=L.random_event)
    events = [e for e in L.db()["events"] if level in ("Усі", e["severity"])]
    for col, stream, title in zip(st.columns(2), ["OT", "IT"],
                                  ["OT / SCADA (IEC-104, АСКОЕ)", "Корпоративний IT (AD, VPN, WAF)"]):
        with col:
            chosen = [e for e in events if e["stream"] == stream]
            st.subheader(title)
            st.caption(f"Подій: {len(chosen)}")
            for e in chosen:
                with st.container(border=True):
                    st.markdown(f"{badge(e['severity'], SEV)} {e['time']} · {e['source']}")
                    st.write(e["msg"])
                    st.caption(e["rule"])
                    st.button("→ В інциденти", key=e["id"], on_click=L.escalate, args=(e["id"],))
    with st.expander("Лог дебагу / Правила детекції"):
        st.code(json.dumps({
            "engine": "VOE-Correlator-Lite v1.4", "ot_mode": "passive-mirror-only",
            "active_rules": ["OT-RULE-104-BURST", "OT-RULE-104-REPLAY",
                             "IT-RULE-AUTH-GEO", "IT-RULE-WAF-ENUM"],
            "last_event_id": L.db()["events"][0]["id"]}, indent=2), language="json")


STAGES = {"Активний": "🔴", "В роботі": "🟡", "Локалізований": "🔵", "Закритий": "🟢"}


def set_stage(inc, key):
    new = st.session_state[key]
    if new and new != inc["status"]:
        L.add_log(inc, f"Статус: {inc['status']} → {new}")
        inc["status"] = new


def incidents():
    left, right = st.columns([1, 2])
    titles = {i["id"]: f"{STAGES[i['status']]} {i['id']} · {i['severity']} · {i['title']}" for i in L.db()["incidents"]}
    iid = left.radio("Інциденти", list(titles), format_func=titles.get, key="selected")
    inc = L.find("incidents", iid)
    with right:
        st.subheader(inc["title"])
        st.markdown(f"{badge(inc['severity'], SEV)} {inc['unit']} · {inc['createdAt']}")
        key = f"stage_{iid}_{inc['status']}"
        st.segmented_control("Статус", list(STAGES), default=inc["status"], key=key,
                             format_func=lambda s: f"{STAGES[s]} {s}", on_change=set_stage, args=(inc, key))
        st.write(inc["summary"])
        done, total = sum(c["done"] for c in inc["checklist"]), len(inc["checklist"])
        st.progress(done / total, text=f"Плейбук ізоляції: {done}/{total}")
        for n, step in enumerate(inc["checklist"]):
            st.checkbox(step["text"], value=step["done"], key=f"{iid}_{n}_{step['done']}",
                        on_change=L.toggle_step, args=(iid, n))
        with st.form("log", clear_on_submit=True):
            text = st.text_input("Новий запис у журнал рішень")
            if st.form_submit_button("Додати") and text.strip():
                L.add_log(inc, text.strip())
                st.toast("Запис додано в журнал рішень", icon="✅")
        for x in inc["log"]:
            st.markdown(f"**{x['time']}** · {x['actor']}: {x['action']}")
        with st.expander("Експорт звіту"):
            raw, md = json.dumps(inc, ensure_ascii=False, indent=2), L.to_markdown(inc)
            st.download_button("⬇ JSON", raw, f"{iid}.json", "application/json")
            st.download_button("⬇ Markdown", md, f"{iid}.md", "text/markdown")
            st.code(md, language="markdown")


def grc():
    m = L.metrics()
    st.subheader("Матриця бізнес-ризиків (динамічна)")
    cells = [
        (st.error if m["crit"] else st.warning, "Втрата зв’язку АСКОЕ", "Високий" if m["crit"] else "Помірний"),
        (st.error, "Атака на OT/SCADA", f"Активних: {m['crit']}"),
        (st.warning, "Компрометація AD/VPN", f"Активних: {m['high']}"),
        (st.success, "Простої резерву", "Низький"),
        (st.warning, "Фішинг споживачів", f"Доменів: {m['phish']}"),
        (st.info, "Аудит доказів", f"СУІБ: {m['coverage']}%"),
    ]
    cols = st.columns(3)
    for n, (box, title, value) in enumerate(cells):
        with cols[n % 3]:
            box(f"**{title}**\n\n{value}")
    st.subheader("Трекінг доказів для перевірок")
    for e in L.db()["evidence"]:
        st.markdown(f"{badge(e['status'])} **{e['name']}** — {e['owner']}, до {e['due']}")


def radar():
    d = L.db()
    left, right = st.columns(2)
    with left:
        st.subheader("Фішингові двійники")
        for n, p in enumerate(d["phishingDomains"]):
            with st.container(border=True):
                st.code(p["domain"], language=None)
                st.caption(f"{p['target']} · Виявлено: {p['detected']} · Ризик: {p['risk']}")
                if p["status"] == "Очікує блокування":
                    st.button("Відправити на блокування", key=f"block_{n}",
                              on_click=L.block_domain, args=(n,))
                else:
                    st.markdown(f":green-badge[{p['status']}]")
    with right:
        st.subheader("Експоновані сервіси та TLS")
        table(d["exposedServices"], {"host": "Хост", "service": "Сервіс", "tls": "TLS", "status": "Статус"})
        st.metric("Згадки про витоки даних", d["leaksCount"], border=True)
