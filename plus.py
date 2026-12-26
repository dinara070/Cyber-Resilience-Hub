"""Додаткові функції: по одному блоку під кожним розділом."""
from datetime import date, datetime
from difflib import SequenceMatcher

import pandas as pd
import streamlit as st

import charts
import logic as L
import tables
import map_page
import more


def show(rows):
    if rows:
        tables.table(rows)
    else:
        st.info("Немає записів")


def day(text):
    return datetime.strptime(text, "%d.%m.%Y").date()


def overview():
    st.subheader("Що впливає на індекс")
    m = L.metrics()
    show([{"Чинник": n, "Кількість": k, "Бали": p} for n, k, p in [
        ("Активні Critical", m["crit"], -8 * m["crit"]),
        ("Активні High", m["high"], -4 * m["high"]),
        ("Домени без блокування", m["phish"], -2 * m["phish"]),
        ("Є ізольовані активи", m["isolated"], 2 if m["isolated"] else 0)]])
    st.caption("База 96 балів, підсумок обмежений діапазоном 35–99.")
    active = [f"- {i['id']} [{i['severity']}] {i['title']}" for i in L.db()["incidents"]
              if i["status"] != "Закритий"]
    text = (f"Передача зміни, {L.TODAY} {L.now()}\nІндекс: {m['score']}%\n\nАктивні інциденти:\n"
            + ("\n".join(active) or "немає"))
    st.download_button("⬇ Звіт передачі зміни", text, "shift.txt")


def assets():
    st.subheader("Ризик-профіль активів")
    d = L.db()
    query = st.text_input("Пошук активу за назвою чи власником").lower()
    show([{"Актив": a["name"],
           "Відкриті вразливості": sum(v["asset"] == a["id"] and v["status"] != "Усунена" for v in more.vulns()),
           "Активні інциденти": sum(i["assetId"] == a["id"] and i["status"] != "Закритий" for i in d["incidents"]),
           "Події": sum(e["source"] == a["name"] for e in d["events"])}
          for a in d["assets"] if query in f"{a['name']} {a['owner']}".lower()])


def telemetry():
    st.subheader("Пошук і джерела подій")
    query = st.text_input("Пошук за повідомленням, правилом або джерелом").lower()
    found = [e for e in L.db()["events"] if query in f"{e['msg']} {e['rule']} {e['source']}".lower()]
    show([{"Подія": e["id"], "Час": e["time"], "Джерело": e["source"], "Рівень": e["severity"],
           "Повідомлення": e["msg"]} for e in found])
    if found:
        charts.bar([e["source"] for e in found])


def incidents():
    st.subheader("Відповідальний і зведення")
    inc = L.find("incidents", st.session_state.selected)
    with st.form("assign"):
        who = st.text_input(f"Відповідальний за {inc['id']}")
        if st.form_submit_button("Призначити") and who.strip():
            inc["assignee"] = who.strip()
            L.add_log(inc, f"Призначено відповідального: {who.strip()}")
            st.rerun()
    pick = st.segmented_control("Статус", ["Усі", "Активний", "В роботі", "Локалізований", "Закритий"], default="Усі")
    show([{"ID": i["id"], "Рівень": i["severity"], "Статус": i["status"],
           "Відповідальний": i.get("assignee", "не призначено")}
          for i in L.db()["incidents"] if pick in (None, "Усі", i["status"])])


def grc():
    st.subheader("Строки доказів")
    rows = L.db()["evidence"]
    show([{"Доказ": e["name"], "Строк": e["due"], "Днів залишилось": (day(e["due"]) - day(L.TODAY)).days}
          for e in sorted(rows, key=lambda e: day(e["due"]))])
    with st.form("evidence_edit"):
        name = st.selectbox("Доказ", [e["name"] for e in rows] + ["Новий доказ"])
        title = st.text_input("Назва нового доказу")
        owner = st.text_input("Власник")
        due = st.date_input("Новий строк", date(2027, 3, 31), format="DD.MM.YYYY")
        if st.form_submit_button("Зберегти"):
            item = next((e for e in rows if e["name"] == name), None)
            if item is None:
                if not title.strip():
                    st.error("Вкажіть назву нового доказу.")
                    return
                item = {"name": title.strip(), "owner": "Не вказано"}
                rows.append(item)
            left = (due - day(L.TODAY)).days
            item["due"] = f"{due:%d.%m.%Y}"
            item["status"] = "Прострочено" if left < 0 else "Скоро спливає" if left <= 30 else "Актуально"
            item["owner"] = owner.strip() or item["owner"]
            st.rerun()


def radar():
    st.subheader("Перевірка підозрілої адреси")
    host = st.text_input("Домен для перевірки").strip().lower()
    host = host.replace("[.]", ".").split("//")[-1].split("/")[0]
    if not host:
        return
    official = [s["host"] for s in L.db()["exposedServices"]]
    words = [w for w in ("voe", "vinnytsia", "energy", "svitlo", "pokazy") if w in host]
    close = any(SequenceMatcher(None, host, o).ratio() > 0.75 for o in official)
    if host in official:
        st.success("Адреса є в переліку власних сервісів.")
    elif words or close:
        st.warning("Схоже на імітацію: " + (", ".join(words) or "подібне написання"))
    else:
        st.info("Явних ознак імітації немає. Це не гарантує, що сайт безпечний.")


def map_extra():
    st.subheader("Планування виїздів")
    rows = map_page.units()
    speed = st.slider("Середня швидкість бригади, км/год", 30, 90, 50)
    show([{"Дільниця": u["name"], "Статус": u["status"],
           "Орієнтовний час, хв": round(map_page.distance(u) * 1.3 / speed * 60)}
          for u in sorted(rows, key=map_page.distance) if u["status"] != "Норма" or u["brigade"]])
    st.caption("Оцінка: відстань по прямій × 1,3. Дорожню обстановку не враховано.")
    if st.button("Повернути всі бригади", disabled=not any(u["brigade"] for u in rows)):
        for u in rows:
            u["brigade"] = False
        st.rerun()


CASES = [
    ("Підрядник просить увімкнути віддалений доступ без заявки.", ["Увімкнути на годину", "Вимагати погоджену заявку"], 1),
    ("На АРМ з’явилося вікно з вимогою викупу.", ["Від’єднати від мережі й повідомити ІБ", "Сплатити"], 0),
    ("Колега просить ваш пароль, щоб закрити зміну.", ["Дати пароль", "Відмовити, звернутися до адміністратора"], 1),
]


def training():
    st.subheader("Додаткові сценарії та результати")
    scores = L.db().setdefault("scores", [])
    with st.form("cases"):
        who = st.text_input("Ім’я учасника")
        answers = [st.radio(q, o, index=None, key=f"c{n}") for n, (q, o, _) in enumerate(CASES)]
        if st.form_submit_button("Зберегти результат"):
            if not who.strip() or None in answers:
                st.error("Вкажіть ім’я та дайте відповідь на всі запитання.")
            else:
                right = sum(a == o[k] for a, (_, o, k) in zip(answers, CASES))
                scores.append({"Учасник": who.strip(), "Правильно": right, "З": len(CASES)})
    show(scores)


def vulnerabilities():
    st.subheader("Строки усунення")
    open_rows = [v for v in more.vulns() if v["status"] != "Усунена"]
    if open_rows:
        with st.form("due"):
            names = {v["id"]: v["title"] for v in open_rows}
            vid = st.selectbox("Вразливість", list(names), format_func=names.get)
            due = st.date_input("Усунути до", date(2027, 1, 15), format="DD.MM.YYYY")
            if st.form_submit_button("Призначити строк"):
                next(v for v in open_rows if v["id"] == vid)["due"] = f"{due:%d.%m.%Y}"
        charts.bar([v["severity"] for v in open_rows])
    show([{"Вразливість": v["title"], "Строк": v.get("due", "не задано")} for v in open_rows])


def works():
    st.subheader("Перетини та скасування")
    rows, names = more.works_rows(), more.asset_names()
    clashes = [f"{names[a['asset']]}: {a['note']} і {b['note']}" for n, a in enumerate(rows)
               for b in rows[n + 1:]
               if a["asset"] == b["asset"] and a["start"] < b["end"] and b["start"] < a["end"]]
    for text in clashes:
        st.warning(f"Вікна перетинаються. {text}")
    if rows:
        n = st.selectbox("Вікно робіт", range(len(rows)),
                         format_func=lambda i: f"{rows[i]['start']}–{rows[i]['end']} {rows[i]['note']}")
        if st.button("Скасувати вікно"):
            rows.pop(n)
            st.rerun()


def analytics():
    st.subheader("Навантаження команди")
    log = [x["actor"] for i in L.db()["incidents"] for x in i["log"]]
    charts.bar(log)
    st.subheader("Інциденти за статусом і рівнем")
    frame = pd.DataFrame(L.db()["incidents"])
    tables.table(pd.crosstab(frame["severity"], frame["status"]).reset_index()
                 .rename(columns={"severity": "Рівень"}).to_dict("records"))


SCREENS = [overview, assets, telemetry, incidents, grc, radar, map_extra, training,
           vulnerabilities, works, analytics]
