"""Пресцентр: повідомлення для людей, перевірка перед публікацією, чутки."""
import re
from html import escape

import streamlit as st

import logic as L
import tables

TEMPLATES = {
    "Відключення світла": "Шановні споживачі! У районі «{area}» тимчасово немає електропостачання. Бригади працюють. "
                          "Наступне повідомлення о {time}.",
    "Відновлення": "У районі «{area}» електропостачання відновлюється. Якщо світла досі немає, "
                   "зверніться на офіційну лінію підтримки. Оновлення о {time}.",
    "Шахраї": "Увага! Зафіксовано фальшиві повідомлення про борги за світло. Не переходьте за посиланнями "
              "та не повідомляйте дані картки. Район: «{area}». Оновлення о {time}.",
    "Збій сервісу": "Кабінет передачі показів тимчасово працює з перебоями (район «{area}»). "
                    "Ми відновлюємо роботу. Оновлення о {time}.",
}
RISKY = {
    "IP-адреса": r"\b\d{1,3}(\.\d{1,3}){3}\b",
    "внутрішній код": r"\b(AST|INC|EVT)-[\w-]+",
    "технічні деталі": r"(?i)scada|iec-?104|vpn|firewall|вразлив|прошивк",
    "облікові дані": r"(?i)парол|логін",
    "передчасний висновок": r"(?i)хакер|кібератак|диверсі",
}
APPROVERS = ("CISO", "EXEC")


def posts():
    return L.db().setdefault("posts", [])


def problems(text):
    return [name for name, rule in RISKY.items() if re.search(rule, text)]


def move(post, status):
    post["status"] = status
    post["history"].append(f"{L.now()} {L.actor()}: {status}")


def phone(text):
    st.html('<div style="max-width:340px;margin:auto;border:8px solid #1e293b;border-radius:34px;background:#0f172a;'
            'padding:18px 14px 30px;color:#f1f5f9"><div style="text-align:center;color:#94a3b8;font-size:12px">'
            f'{L.now()}</div><div style="margin:14px 0 4px;font-weight:700">🛡️ ВОЕ (демо)</div>'
            '<div style="background:#1d4ed8;border-radius:4px 18px 18px 18px;padding:12px;line-height:1.5;'
            f'overflow-wrap:anywhere">{escape(text)}</div></div>')


def composer():
    left, right = st.columns([3, 2])
    with left:
        kind = st.selectbox("Ситуація", list(TEMPLATES))
        area = st.selectbox("Район", ["Вінницький", "Гайсинський", "Жмеринський", "Могилів-Подільський",
                                      "Тульчинський", "Хмільницький"])
        when = st.time_input("Коли буде наступне оновлення")
        text = st.text_area("Текст повідомлення",
                            TEMPLATES[kind].format(area=area, time=f"{when:%H:%M}"),
                            height=160, key=f"text_{kind}_{area}_{when}")
        found = problems(text)
        st.caption(f"Символів: {len(text)}")
        if found:
            st.html(f'<div style="color:#fbbf24">⚠️ Приберіть перед публікацією: {", ".join(found)}.</div>')
        else:
            st.html('<div style="color:#34d399">✓ Автоперевірка не знайшла ризикованих слів. '
                    'Факти все одно перевірте.</div>')
        if st.button("Передати на погодження", disabled=bool(found) or not text.strip()):
            posts().insert(0, {"kind": kind, "area": area, "text": text.strip(), "status": "Чернетка",
                               "history": [f"{L.now()} {L.actor()}: створено"]})
            st.toast("Чернетку додано в чергу")
    with right:
        phone(text)


def queue():
    if not posts():
        st.markdown("Черга порожня. Складіть повідомлення на вкладці «Скласти».")
    allowed = st.session_state.role in APPROVERS
    if posts() and not allowed:
        st.caption("Погоджувати можуть ролі CISO та Керівництво. Роль перемикається вгорі сторінки.")
    for n, p in enumerate(posts()):
        with st.container(border=True):
            st.markdown(f"**{p['kind']}**, {p['area']} р-н. Статус: **{p['status']}**")
            st.write(p["text"])
            st.caption(" → ".join(p["history"]))
            if p["status"] == "Чернетка":
                st.button("Погодити", key=f"ok_{n}", disabled=not allowed, on_click=move, args=(p, "Погоджено"))
            elif p["status"] == "Погоджено":
                st.button("Позначити опублікованим", key=f"pub_{n}", on_click=move, args=(p, "Опубліковано"))
    st.caption("Демо: застосунок нікуди не надсилає повідомлення.")


def rumors():
    rows = L.db().setdefault("rumors", [
        {"Чутка": "Світла не буде тиждень", "Вердикт": "Неправда", "Відповідь": "Графік повідомляємо офіційно."}])
    with st.form("rumor", clear_on_submit=True):
        rumor = st.text_input("Що говорять люди")
        verdict = st.selectbox("Вердикт", ["Перевіряється", "Правда", "Неправда"])
        reply = st.text_input("Коротка відповідь")
        if st.form_submit_button("Додати") and rumor.strip():
            rows.insert(0, {"Чутка": rumor.strip(), "Вердикт": verdict, "Відповідь": reply.strip() or "—"})
    tables.table(rows)


def screen():
    a, b, c = st.columns(3)
    a.metric("Чекають погодження", sum(p["status"] == "Чернетка" for p in posts()), border=True)
    b.metric("Готові до публікації", sum(p["status"] == "Погоджено" for p in posts()), border=True)
    c.metric("Опубліковано", sum(p["status"] == "Опубліковано" for p in posts()), border=True)
    one, two, three = st.tabs(["✍️ Скласти", "✅ Погодження", "🗣️ Чутки"])
    with one:
        composer()
    with two:
        queue()
    with three:
        rumors()
