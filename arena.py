"""Полігон захисту: бюджет, щити та умовні сценарії атак (без технічних деталей)."""
from itertools import combinations

import streamlit as st

import logic as L
import tables

BUDGET = 10
SHIELDS = {"🎓 Навчання персоналу": 2, "🔑 MFA": 2, "🧱 Сегментація OT": 4, "👁️ Моніторинг 24/7": 4,
           "💾 Ізольовані копії": 3, "🩹 Своєчасні оновлення": 3, "📋 План реагування": 2}
T, M, S, W, B, U, P = SHIELDS
ATTACKS = {
    "Фішинг до диспетчерської": [("Лист співробітнику", [T]), ("Викрадений пароль", [M]),
                                 ("Перехід до мережі OT", [S]), ("Вплив на телемеханіку", [W, P])],
    "Шифрувальник в офісі": [("Шкідливе вкладення", [T]), ("Запуск на комп’ютері", [U]),
                             ("Поширення мережею", [S, W]), ("Втрата даних", [B])],
    "Злам віддаленого доступу": [("Вразливий шлюз", [U]), ("Вхід під чужим записом", [M]),
                                 ("Права адміністратора", [W]), ("Тривалий простій", [P, B])],
}


def result(owned, steps):
    """Номер кроку, на якому атаку зупинено, і кількість кроків із захистом."""
    covered = [any(x in owned for x in blockers) for _, blockers in steps]
    stop = covered.index(True) if True in covered else None
    return stop, sum(covered)


def score(owned):
    total = 0
    for steps in ATTACKS.values():
        stop, layers = result(owned, steps)
        total += (0 if stop is None else (4 - stop) * 6) + layers * 3
    return round(total / (len(ATTACKS) * 36) * 100)


@st.cache_data
def best():
    sets = (c for n in range(len(SHIELDS) + 1) for c in combinations(SHIELDS, n)
            if sum(SHIELDS[x] for x in c) <= BUDGET)
    return max(sets, key=score)


def chain(owned, steps):
    stop, _ = result(owned, steps)
    html = ""
    for n, (title, blockers) in enumerate(steps):
        if stop is None or n < stop:
            color, icon, note = "#f87171", "💥", "Атака пройшла"
        elif n == stop:
            color, icon, note = "#34d399", "🛡️", "Тут зупинено: " + ", ".join(x for x in blockers if x in owned)
        else:
            color, icon, note = "#475569", "💤", "Атака сюди не дійшла"
        html += (f'<div style="flex:1;min-width:150px;background:#111827;border:2px solid {color};border-radius:16px;'
                 f'padding:14px;text-align:center;color:#f1f5f9"><div style="font-size:30px">{icon}</div>'
                 f'<b>{title}</b><div style="color:{color};font-size:13px">{note}</div></div>')
    st.html(f'<div style="display:flex;flex-wrap:wrap;gap:10px">{html}</div>')


def screen():
    st.caption(f"У вас {BUDGET} монет. Виберіть щити та перевірте, чи витримає оборона. Сценарії умовні.")
    owned = st.pills("Щити", list(SHIELDS), selection_mode="multi", key="shields",
                     format_func=lambda x: f"{x} · {SHIELDS[x]} 🪙") or []
    spent = sum(SHIELDS[x] for x in owned)
    st.progress(min(spent / BUDGET, 1.0), text=f"Витрачено {spent} з {BUDGET} монет")
    if spent > BUDGET:
        st.html('<div style="color:#f87171">Бюджет перевищено. Приберіть один зі щитів.</div>')
        return
    for name, steps in ATTACKS.items():
        st.subheader(name)
        chain(owned, steps)

    mine = score(owned)
    st.metric("Оцінка стійкості", f"{mine} зі 100", border=True)
    history = L.db().setdefault("defences", [])
    a, b = st.columns(2)
    if a.button("Зберегти стратегію", disabled=not owned, width="stretch"):
        history.append({"Стратегія": ", ".join(owned), "Монет": spent, "Оцінка": mine})
    if b.toggle("Показати найсильніший набір"):
        top = best()
        st.markdown(f"**{score(top)} зі 100:** {', '.join(top)}. Це оцінка за правилами гри, "
                    "а не порада щодо реального бюджету.")
    if history:
        tables.table(sorted(history, key=lambda x: -x["Оцінка"]))
