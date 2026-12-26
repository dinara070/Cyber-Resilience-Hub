"""Пресцентр: повідомлення для людей, перевірка перед публікацією, чутки."""
import re
from html import escape

import streamlit as st

import logic as L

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


CHANNELS = {"📱 SMS": 134, "✈️ Telegram": 500, "🌐 Сайт": 1000, "📻 Радіо": 300}
TONES = {"Стисло": ("", ""), "Спокійно": ("", " Дякуємо за розуміння."), "Терміново": ("Терміново! ", "")}
TIPS = {"Без поради": "", "Зарядити пристрої": " Зарядіть телефони та ліхтарики.",
        "Захистити техніку": " Вимкніть чутливу техніку з розеток, перевірте захист від перепадів.",
        "Обережно з посиланнями": " Не переходьте за посиланнями з незнайомих повідомлень."}


def preview(channel, text):
    safe, now = escape(text), L.now()
    if channel == "📻 Радіо":
        seconds = max(1, round(len(text.split()) / 2.2))
        bars = "".join(f'<i style="width:5px;height:{10 + (n * 17) % 38}px;background:#38bdf8;border-radius:3px"></i>'
                       for n in range(34))
        box("#f87171", f'<b style="color:#f87171">● В ЕФІРІ (демо)</b><div style="display:flex;gap:3px;'
                       f'align-items:center;justify-content:center;height:60px">{bars}</div><p>{safe}</p>'
                       f'<span style="color:#94a3b8">Читати приблизно {seconds} с</span>')
    elif channel == "🌐 Сайт":
        box("#38bdf8", f'<div style="color:#64748b;font-size:12px">● ● ●  voe.demo</div>'
                       f'<div style="background:#3b2a0b;color:#fde68a;border-radius:10px;padding:12px;margin:10px 0">'
                       f'<b>⚠️ Важливо для споживачів</b><p>{safe}</p></div>'
                       f'<span style="color:#94a3b8;font-size:12px">Оновлено о {now}</span>')
    elif channel == "✈️ Telegram":
        box("#2aabee", f'<b style="color:#7dd3fc">ВОЕ, офіційний канал (демо)</b>'
                       f'<div style="background:#1e3a5f;border-radius:16px 16px 16px 4px;padding:12px;margin-top:10px">'
                       f'{safe}<div style="text-align:right;color:#94a3b8;font-size:12px">{now}</div></div>')
    else:
        phone(text)


def composer():
    left, right = st.columns([3, 2], gap="large")
    with left:
        kind = st.pills("Ситуація", list(TEMPLATES), default=list(TEMPLATES)[0]) or list(TEMPLATES)[0]
        channel = st.segmented_control("Канал", list(CHANNELS), default="📱 SMS") or "📱 SMS"
        a, b = st.columns(2)
        area = a.selectbox("Район", ["Вінницький", "Гайсинський", "Жмеринський", "Могилів-Подільський",
                                     "Тульчинський", "Хмільницький"])
        when = b.time_input("Наступне оновлення о")
        a, b = st.columns(2)
        tone = a.selectbox("Тон", list(TONES))
        tip = b.selectbox("Порада людям", list(TIPS))
        start, end = TONES[tone]
        ready = start + TEMPLATES[kind].format(area=area, time=f"{when:%H:%M}") + TIPS[tip] + end
        text = st.text_area("Текст повідомлення (можна редагувати)", ready, height=150,
                            key=f"text_{kind}_{area}_{when}_{tone}_{tip}")
    found = problems(text)
    checks = [("Названо район", area in text), ("Є час оновлення", bool(re.search(r"\d{1,2}:\d{2}", text))),
              ("Немає ризикованих слів", not found), ("Довжина підходить каналу", len(text) <= CHANNELS[channel]),
              ("Є порада людям", bool(re.search(r"(?i)зверніться|зарядіть|вимкніть|не переходьте|перевірте", text)))]
    score = sum(ok for _, ok in checks) * 20
    with right:
        preview(channel, text)
        color = "#34d399" if score >= 80 else "#fbbf24" if score >= 60 else "#f87171"
        items = "".join(f"<div>{'✅' if ok else '⬜'} {name}</div>" for name, ok in checks)
        parts = 1 if len(text) <= 70 else -(-len(text) // 67)
        box(color, f'<b>Готовність: <span style="color:{color}">{score}%</span></b>{items}'
                   f'<div style="color:#94a3b8;font-size:13px">Символів: {len(text)}. SMS-частин: {parts}.</div>')
    with left:
        if found:
            st.html(f'<div style="color:#fbbf24">⚠️ Приберіть перед погодженням: {", ".join(found)}.</div>')
        if st.button("🚀 Передати на погодження", disabled=bool(found) or not text.strip(), width="stretch"):
            draft(kind, f"{area} район", text.strip())
            st.rerun()


STAGES = [("Чернетка", "📝 Чернетки", "#fbbf24"), ("Погоджено", "✅ Погоджено", "#38bdf8"),
          ("Опубліковано", "📢 В ефірі", "#34d399")]
VERDICTS = {"Неправда": "#f87171", "Правда": "#34d399", "Перевіряється": "#fbbf24"}


def draft(kind, area, text):
    posts().insert(0, {"kind": kind, "area": area, "text": text, "status": "Чернетка",
                       "history": [f"{L.now()} {L.actor()}: створено"]})
    st.toast("Чернетку додано на дошку")


def box(color, body):
    st.html(f'<div style="background:#111827;border:1px solid {color}55;border-top:4px solid {color};'
            f'border-radius:14px;padding:14px;color:#f1f5f9;overflow-wrap:anywhere;line-height:1.5">{body}</div>')


def queue():
    allowed = st.session_state.role in APPROVERS
    st.caption("Шлях повідомлення: чернетка → погодження (CISO або Керівництво) → ефір.")
    for col, (status, title, color) in zip(st.columns(3), STAGES):
        with col:
            items = [p for p in posts() if p["status"] == status]
            box(color, f"<b>{title}</b> <span style='float:right'>{len(items)}</span>")
            if not items:
                box("#334155", "<div style='text-align:center;color:#94a3b8;padding:18px 0'>Поки порожньо</div>")
            for p in items:
                n = posts().index(p)
                box(color, f"<b>{escape(p['kind'])}</b><div style='color:#94a3b8;font-size:13px'>{escape(p['area'])}"
                           f"</div><p>{escape(p['text'])}</p><div style='color:#94a3b8;font-size:12px'>"
                           f"{escape(p['history'][-1])}</div>")
                if status == "Чернетка":
                    st.button("Погодити", key=f"ok_{n}", disabled=not allowed, on_click=move,
                              args=(p, "Погоджено"), width="stretch")
                elif status == "Погоджено":
                    st.button("Опублікувати (демо)", key=f"pub_{n}", on_click=move,
                              args=(p, "Опубліковано"), width="stretch")
    if not posts():
        st.button("✨ Створити приклад чернетки", on_click=draft,
                  args=("Шахраї", "Жмеринський район",
                        "Увага! Шахраї надсилають фальшиві рахунки за світло. Не переходьте за посиланнями."))
    elif not allowed:
        st.caption("Щоб погодити, виберіть угорі роль CISO або Керівництво.")
    st.caption("Демо: застосунок нікуди не надсилає повідомлення.")


def heard(rumor):
    rumor["heard"] = rumor.get("heard", 1) + 1


def set_verdict(rumor, key):
    if st.session_state[key]:
        rumor["Вердикт"] = st.session_state[key]


def rumors():
    rows = L.db().setdefault("rumors", [
        {"Чутка": "Світла не буде тиждень", "Вердикт": "Неправда", "Відповідь": "Графік повідомляємо офіційно.",
         "heard": 7},
        {"Чутка": "За SMS із посиланням треба доплатити за світло", "Вердикт": "Перевіряється",
         "Відповідь": "Не переходьте за посиланням, доки триває перевірка.", "heard": 4}])
    total = sum(r.get("heard", 1) for r in rows)
    false = sum(r.get("heard", 1) for r in rows if r["Вердикт"] != "Правда")
    heat = round(false / total * 100) if total else 0
    st.progress(heat / 100, text=f"🌡️ Температура чуток: {heat}% згадок неправдиві або не перевірені")

    cols = st.columns(2)
    for n, r in enumerate(sorted(rows, key=lambda x: -x.get("heard", 1))):
        with cols[n % 2]:
            color = VERDICTS[r["Вердикт"]]
            box(color, f"<span style='float:right;color:{color};border:2px solid {color};border-radius:8px;"
                       f"padding:2px 10px;font-weight:700;transform:rotate(4deg)'>{r['Вердикт']}</span>"
                       f"<b>«{escape(r['Чутка'])}»</b><p style='color:#cbd5e1'>{escape(r['Відповідь'])}</p>"
                       f"<span style='color:#94a3b8;font-size:13px'>👂 Почули: {r.get('heard', 1)}</span>")
            key = f"verdict_{rows.index(r)}_{r['Вердикт']}"
            st.segmented_control("Вердикт", list(VERDICTS), default=r["Вердикт"], key=key,
                                 on_change=set_verdict, args=(r, key), label_visibility="collapsed")
            a, b = st.columns(2)
            a.button("👂 Я теж чув", key=f"heard_{rows.index(r)}", on_click=heard, args=(r,), width="stretch")
            reply = f"Щодо чутки «{r['Чутка']}». {r['Відповідь']}"
            b.button("✍️ У чернетку", key=f"reply_{rows.index(r)}", on_click=draft,
                     args=("Відповідь на чутку", "Уся область", reply), width="stretch",
                     disabled=r["Вердикт"] == "Перевіряється" or bool(problems(reply)))

    with st.form("rumor", clear_on_submit=True):
        rumor = st.text_input("Нова чутка: що говорять люди")
        verdict = st.selectbox("Вердикт", list(VERDICTS), index=2)
        reply = st.text_input("Коротка відповідь")
        if st.form_submit_button("Додати чутку") and rumor.strip():
            rows.append({"Чутка": rumor.strip(), "Вердикт": verdict, "Відповідь": reply.strip() or "—", "heard": 1})
            st.rerun()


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
