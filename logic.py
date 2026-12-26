"""Стан, розрахунок KPI та дії (без верстки)."""
import json
import random
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import streamlit as st

TODAY = "24.12.2026"  # демо-дата, як в оригіналі
PAGES = ["Огляд та Індекс", "Реєстр активів і зон", "Телеметрія та кореляція",
         "Центр інцидентів", "GRC, Ризики та Комплаєнс", "Зовнішній радар", "Карта області", "Навчання",
         "Вразливості", "Планові роботи", "SLA та журнал", "Штаб блекауту", "Пресцентр", "Полігон захисту"]


def init_state():
    if "db" not in st.session_state:
        path = Path(__file__).with_name("data.json")
        st.session_state.db = json.loads(path.read_text(encoding="utf-8"))
        st.session_state.selected = st.session_state.db["incidents"][0]["id"]


def db():
    return st.session_state.db


def now():
    return datetime.now(ZoneInfo("Europe/Kyiv")).strftime("%H:%M")


def actor():
    return db()["roles"][st.session_state.role]["name"]


def find(table, item_id):
    return next(x for x in db()[table] if x["id"] == item_id)


def metrics():
    d = db()
    active = [i for i in d["incidents"] if i["status"] != "Закритий"]
    crit = sum(i["severity"] == "Critical" for i in active)
    high = sum(i["severity"] == "High" for i in active)
    isolated = sum(a["status"] == "Ізольовано" for a in d["assets"])
    phish = sum(p["status"] == "Очікує блокування" for p in d["phishingDomains"])
    score = 96 - crit * 8 - high * 4 - phish * 2 + (2 if isolated else 0)
    ok = sum(e["status"] == "Актуально" for e in d["evidence"])
    soon = sum(e["status"] == "Скоро спливає" for e in d["evidence"])
    return {"score": max(35, min(99, score)), "active": len(active), "crit": crit,
            "high": high, "isolated": isolated, "phish": phish,
            "coverage": int((ok + soon * 0.5) / len(d["evidence"]) * 100 + 0.5)}


def add_event(stream, source, severity, msg, rule):
    eid = f"EVT-{max(int(e['id'][4:]) for e in db()['events']) + 1}"
    db()["events"].insert(0, {
        "id": eid, "stream": stream, "source": source, "severity": severity,
        "msg": msg, "rule": rule, "time": f"{now()}:{random.randint(0, 59):02d}"})


def add_incident(title, unit, severity, asset, summary, steps, who, action, first_done=False):
    iid = f"INC-2026-{41 + len(db()['incidents']):03d}"
    db()["incidents"].insert(0, {
        "id": iid, "title": title, "unit": unit, "severity": severity,
        "status": "Активний", "assetId": asset, "createdAt": f"{TODAY} {now()}",
        "summary": summary,
        "checklist": [{"text": s, "done": first_done and n == 0} for n, s in enumerate(steps)],
        "log": [{"time": now(), "actor": who, "action": action}]})
    st.session_state.selected = iid
    return iid


def simulate(kind):
    if kind == "askoe":
        add_event("OT", "Шлюз АСКОЕ-Центр", "Critical",
                  "[СИМУЛЯЦІЯ] Сплеск позаштатних команд конфігурації IEC-104 Type 102",
                  "OT-RULE-104-CFG-ANOM")
        add_incident("[СИМУЛЯЦІЯ] Аномалія опитування АСКОЕ (IEC-104)", "Вінницький р-н",
                     "Critical", "AST-02",
                     "Синтетичний сценарій: виявлено спробу несанкціонованого читання конфігурації шлюзу обліку.",
                     ["Підтвердити відсутність планових робіт із диспетчером",
                      "Перевести шлюз у резервний/ізольований режим",
                      "Зібрати дамп логів для розбору ІБ"],
                     "Система симуляції", "Згенеровано критичний OT-інцидент")
        find("assets", "AST-02")["status"] = "Попередження"
        st.toast("Запущено симуляцію: Аномалія АСКОЕ (Critical)", icon="🚨")
    elif kind == "vpn":
        add_event("IT", "VPN-Концентратор HQ", "High",
                  "[СИМУЛЯЦІЯ] Неможливе переміщення: вхід з нової ASN та запит до AD-Controller",
                  "IT-RULE-VPN-IMP-TRAVEL")
        add_incident("[СИМУЛЯЦІЯ] Компрометація облікового запису VPN", "Управління ІТ",
                     "High", "AST-06",
                     "Синтетичний сценарій: аномальна сесія адміністратора з нетипової підмережі.",
                     ["Скинути активну сесію VPN та заблокувати обліковий запис",
                      "Виконати примусове скидання MFA-токенів",
                      "Перевірити журнали AD на створення нових привілейованих акаунтів"],
                     "Система симуляції", "Згенеровано IT-інцидент компрометації VPN")
        st.toast("Запущено симуляцію: Компрометація VPN (High)", icon="⚠️")
    else:
        domain = f"voe-pay-{random.randint(10, 98)}[.]example"
        db()["phishingDomains"].insert(0, {
            "domain": domain, "target": "Фейкова оплата показів", "detected": TODAY,
            "risk": "Високий", "status": "Очікує блокування"})
        add_event("IT", "Зовнішній радар", "Medium",
                  f"[СИМУЛЯЦІЯ] Виявлено новий фішинговий двійник: {domain}",
                  "EXT-RULE-BRAND-CLONE")
        st.toast(f"Виявлено фішинговий двійник: {domain}", icon="⚠️")


def random_event():
    pick = random.choice([
        ("OT", "ПС Жмеринка-Західна — SCADA Gate", "Medium", "Короткочасна затримка відповіді телеметрії (+180 мс)", "OT-RULE-LAT-SPIKE"),
        ("IT", "AD-Controller HQ", "High", "Серія невдалих спроб Kerberos pre-auth (user: svc_billing)", "IT-RULE-KRB-BRUTE"),
        ("IT", "Кабінет передачі показів", "Info", "Автоматичне оновлення правил фільтрації WAF", "IT-RULE-WAF-UPD"),
        ("OT", "Шлюз АСКОЕ-Центр", "Critical", "Виявлено повторне відтворення пакетів (Replay signature)", "OT-RULE-104-REPLAY"),
    ])
    add_event(*pick)
    st.toast(f"Нова подія ({pick[0]} / {pick[2]})")


def escalate(event_id):
    e = find("events", event_id)
    ot = e["stream"] == "OT"
    iid = add_incident(
        e["msg"], "Диспетчерська служба" if ot else "Корпоративний ІТ",
        "Medium" if e["severity"] in ("Info", "Low") else e["severity"],
        "AST-02" if ot else "AST-03",
        f"Ескальовано з конвеєра телеметрії ({e['id']}, правило {e['rule']}). Джерело: {e['source']}.",
        ["Провести первинний тріаж події", "Підтвердити статус із власником активу",
         "Застосувати ізоляцію або оновити правило"],
        actor(), f"Ескальовано подію {e['id']} у новий інцидент", first_done=True)
    st.session_state.page = PAGES[3]
    st.toast(f"Створено інцидент {iid}", icon="⚠️")


def add_log(incident, text):
    incident["log"].insert(0, {"time": now(), "actor": actor(), "action": text})


def toggle_isolation(asset_id):
    a = find("assets", asset_id)
    previous = a["status"]
    isolate = previous != "Ізольовано"
    a["status"] = "Ізольовано" if isolate else "Норма"
    text = (f"Актив «{a['name']}» переведено в режим ізоляції/резерву (було: {previous})"
            if isolate else f"Відновлено штатний режим роботи активу «{a['name']}»")
    active = next((i for i in db()["incidents"] if i["status"] != "Закритий"), None)
    if active:
        add_log(active, text)
    st.toast(text)


def toggle_step(incident_id, index):
    inc = find("incidents", incident_id)
    step = inc["checklist"][index]
    step["done"] = not step["done"]
    add_log(inc, f"{'Виконано' if step['done'] else 'Знято відмітку'} крок плейбуку: «{step['text']}»")


def block_domain(index):
    d = db()["phishingDomains"][index]
    d["status"] = "На блокуванні"
    st.toast(f"Домен {d['domain']} відправлено на блокування", icon="✅")


def to_markdown(i):
    done = sum(c["done"] for c in i["checklist"])
    steps = "\n".join(f"- [{'x' if c['done'] else ' '}] {c['text']}" for c in i["checklist"])
    log = "\n".join(f"- **{x['time']}** ({x['actor']}): {x['action']}" for x in i["log"])
    return (f"# Звіт про інцидент: {i['id']}\n\n- **Назва:** {i['title']}\n"
            f"- **Підрозділ:** {i['unit']}\n- **Критичність:** {i['severity']}\n"
            f"- **Статус:** {i['status']}\n- **Створено:** {i['createdAt']}\n"
            f"- **Прогрес плейбуку:** {done}/{len(i['checklist'])}\n\n"
            f"## Опис\n{i['summary']}\n\n## Плейбук ізоляції\n{steps}\n\n## Журнал рішень\n{log}")
