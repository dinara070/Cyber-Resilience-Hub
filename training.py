"""Навчання у форматі гри: чергова зміна, пошук фішингу, рейтинг."""
from html import escape

import streamlit as st

import logic as L
import tables

# ситуація, варіанти, номер правильного, шкода за помилку, пояснення
SHIFT = [
    ("07:40. Лист «від директора»: терміново ввести пароль, щоб не заблокували пошту.",
     ["Ввести пароль, директор чекає", "Повідомити SOC, не відкриваючи посилання", "Переслати колегам"], 1, 20,
     "Поспіх і тиск є типовими ознаками фішингу."),
    ("09:15. Біля АРМ диспетчера лежить флешка з написом «Зарплата».",
     ["Віднести в ІБ, не підключаючи", "Відкрити й знайти власника", "Залишити собі"], 0, 25,
     "Невідомий носій може запустити шкідливий код."),
    ("11:30. «Техпідтримка» телефонує і просить код MFA.",
     ["Назвати код", "Назвати лише частину", "Відмовити й повідомити ІБ"], 2, 20,
     "Код MFA не повідомляють нікому."),
    ("14:05. Шлюз АСКОЕ надсилає у 4 рази більше запитів, ніж зазвичай.",
     ["Чекати до кінця зміни", "Звірити планові роботи та відкрити інцидент", "Одразу вимкнути шлюз"], 1, 25,
     "Спершу перевірка з диспетчером і фіксація, без самовільних вимкнень."),
    ("17:50. Підрядник просить віддалений доступ «на 10 хвилин» без заявки.",
     ["Вимагати погоджену заявку", "Дати свій обліковий запис", "Увімкнути доступ до ранку"], 0, 20,
     "Доступ надають лише за погодженою заявкою."),
]
MAIL = [
    ("billing@voe-pay.example", "Ваш борг 4 812 грн. Сплатіть за 2 години, інакше вимкнемо світло.", True,
     "Сторонній домен, погроза та обмежений час."),
    ("Оголошення на внутрішньому порталі", "У п’ятницю з 18:00 планове оновлення пошти. Нічого робити не треба.", False,
     "Не просить даних чи переходів і опубліковане у внутрішньому каналі."),
    ("it-support@vinnytsia-help.test", "Надішліть у відповідь свій логін і пароль для перенесення скриньки.", True,
     "Справжня підтримка не просить паролі."),
    ("Колега в робочому чаті", "Протокол наради лежить у спільній папці відділу, як домовлялись.", False,
     "Очікуване повідомлення з посиланням на відомий ресурс."),
]


def reset_game():
    st.session_state.game = {"step": 0, "hp": 100, "right": 0, "note": None, "saved": False}


def answer(choice):
    g = st.session_state.game
    _, _, correct, damage, why = SHIFT[g["step"]]
    ok = choice == correct
    g["right"] += ok
    g["hp"] -= 0 if ok else damage
    g["note"] = (ok, why if ok else f"{why} Місто втратило {damage}% захисту.")
    g["step"] += 1


def city(hp):
    lit = round(hp / 100 * 24)
    color = "#34d399" if hp >= 80 else "#fbbf24" if hp >= 50 else "#f87171"
    houses = "".join(
        f'<div style="flex:1;height:{34 + (n * 37) % 46}px;border-radius:4px 4px 0 0;background:#16213a;'
        f'display:flex;justify-content:center;padding-top:8px"><i style="width:45%;height:12px;border-radius:2px;'
        f'background:{"#fde047" if (n * 7) % 24 < lit else "#2a3550"};'
        f'box-shadow:{"0 0 12px #fde047" if (n * 7) % 24 < lit else "none"}"></i></div>' for n in range(24))
    st.html(f'<div style="background:#0f172a;border:1px solid #26344d;border-radius:16px;padding:16px 16px 0">'
            f'<div style="color:#f1f5f9;font-weight:700">Місто під захистом: <span style="color:{color}">{hp}%</span></div>'
            f'<div style="display:flex;align-items:flex-end;gap:4px;margin-top:12px">{houses}</div></div>')


def save(name, right, total, game):
    L.db().setdefault("scores", []).append({"Учасник": name, "Вправа": game, "Правильно": right, "З": total})


def shift():
    if "game" not in st.session_state:
        reset_game()
    g = st.session_state.game
    city(g["hp"])
    st.progress(g["step"] / len(SHIFT), text=f"Пройдено ситуацій: {g['step']} з {len(SHIFT)}")
    if g["note"]:
        ok, why = g["note"]
        (st.success if ok else st.error)(why)
    if g["step"] < len(SHIFT):
        story, options = SHIFT[g["step"]][:2]
        with st.container(border=True):
            st.markdown(f"#### {story}")
            for n, option in enumerate(options):
                st.button(option, key=f"shift_{g['step']}_{n}", on_click=answer, args=(n,), width="stretch")
        return
    rank = ("🏆 Хранитель енергомережі" if g["hp"] == 100 else "🛡️ Надійний черговий" if g["hp"] >= 60
            else "📚 Стажер: пройдіть зміну ще раз")
    st.subheader(rank)
    name = st.text_input("Ваше ім’я для рейтингу та відзнаки").strip()
    if name:
        a, b = st.columns(2)
        if a.button("Записати в рейтинг", disabled=g["saved"], width="stretch"):
            save(name, g["right"], len(SHIFT), "Чергова зміна")
            g["saved"] = True
            st.rerun()
        card = (f'<meta charset="utf-8"><body style="background:#0b0f17;color:#f1f5f9;font-family:sans-serif;'
                f'text-align:center;padding:60px"><h1>ВОЕ КіберЩит</h1><h2>{escape(name)}</h2><h3>{rank}</h3>'
                f'<p>Захист міста: {g["hp"]}%. Правильних рішень: {g["right"]} з {len(SHIFT)}.</p>'
                f'<p>Навчальна демо-відзнака, {L.TODAY}</p></body>')
        b.download_button("⬇ Відзнака", card, "vidznaka.html", "text/html", width="stretch")
    st.button("Почати нову зміну", on_click=reset_game)


def phishing():
    st.caption("Для кожного повідомлення вирішіть: довіряти чи це пастка.")
    picks = []
    for n, (sender, body, *_) in enumerate(MAIL):
        with st.container(border=True):
            st.markdown(f"**{sender}**")
            st.write(body)
            picks.append(st.segmented_control("Ваше рішення", ["✅ Довіряю", "🎣 Фішинг"], key=f"mail_{n}"))
    if None in picks:
        st.info(f"Залишилось оцінити: {picks.count(None)}")
        return
    results = [("Фішинг" in p) == bad for p, (_, _, bad, _) in zip(picks, MAIL)]
    for ok, (sender, _, _, why) in zip(results, MAIL):
        (st.success if ok else st.error)(f"{sender}: {why}")
    st.subheader(f"Розпізнано {sum(results)} з {len(MAIL)}")


def rating():
    rows = sorted(L.db().get("scores", []), key=lambda r: r["Правильно"] / r["З"], reverse=True)
    tables.table([{"Місце": n, "Учасник": r["Учасник"], "Вправа": r.get("Вправа", "Сценарії"),
                   "Результат": f"{r['Правильно']} з {r['З']}"} for n, r in enumerate(rows, 1)])


def screen():
    a, b, c = st.tabs(["⚡ Чергова зміна", "🎣 Знайди фішинг", "🏆 Рейтинг"])
    with a:
        shift()
    with b:
        phishing()
    with c:
        rating()
