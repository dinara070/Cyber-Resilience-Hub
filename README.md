# ВОЕ КіберЩит — Cyber Resilience Hub (Streamlit)

Демо з синтетичними даними. Потрібен Python 3.10+.

    pip install -r requirements.txt
    streamlit run app.py

- `app.py` — запуск застосунку
- `views.py`, `ui.py` — екрани, стиль, верхнє меню
- `extras.py` — додаткові кнопки
- `map_page.py` — карта області (основна дільниця: Шаргород) і тренажер
- `logic.py` — стан, KPI, симуляції, дії
- `data.json` — початкові дані
- `.streamlit/config.toml` — темна тема

Зміни живуть лише в поточній сесії браузера (як і в HTML-версії).
