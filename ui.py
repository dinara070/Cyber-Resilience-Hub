"""Стиль як у HTML-версії, шапка та головний екран."""
import streamlit as st

import logic as L

COLORS = {"SOC": "#38bdf8", "OT": "#fbbf24", "CISO": "#34d399", "EXEC": "#c084fc"}

CSS = """<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700&display=swap');
.stApp{background:#0b0f17;font-family:Inter,sans-serif}
[data-testid="stHeader"],[data-testid="stSidebar"]{display:none}
.block-container{max-width:100%;padding:1.2rem 2rem}
.brand{display:flex;gap:14px;align-items:center}
.logo{width:50px;height:50px;border-radius:12px;background:#10273d;border:1px solid #1e4a6e;display:flex;align-items:center;justify-content:center;font-size:24px}
.brand b{font-size:22px}.muted{color:#94a3b8;font-size:14px}
.demo{color:#fbbf24;background:#2b2314;border:1px solid #6b4e12;border-radius:14px;padding:3px 10px;font-size:12px;font-weight:700;margin-left:8px}
.st-key-page{border-block:1px solid #1e293b;padding:8px 0}
.st-key-page [role="radiogroup"]{flex-wrap:wrap;gap:8px;width:100%}
.st-key-page [role="radiogroup"] label{padding:10px 14px;border-radius:12px;border:1px solid transparent;white-space:nowrap;margin:0}
.st-key-page [role="radiogroup"] label>div:first-child:not(:only-child){display:none}
.st-key-page label:has(input:checked){background:#10273d;border-color:#1e5a85;color:#38bdf8}
.st-key-sim button{background:linear-gradient(90deg,#f59e0b,#f97316);border:0;color:#111;font-weight:700;border-radius:12px;min-height:50px}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:20px;margin:8px 0 14px}
.kpi{background:#141b2b;border:1px solid #1e293b;border-radius:18px;padding:20px;min-height:152px}
.kpi:first-child{border-color:#1e4a6e}
.kpi .v{font-size:34px;font-weight:700;margin:8px 0}
.row{display:flex;justify-content:space-between;align-items:center;gap:8px}
.bar{height:9px;border-radius:5px;background:#1e293b}.bar div{height:100%;border-radius:5px;background:#f59e0b}
.st-key-matrix,[data-testid="stForm"]{background:#141b2b;border:1px solid #1e293b;border-radius:18px;padding:20px}
.stButton button,.stDownloadButton button{border-radius:10px}
/* читабельність незалежно від теми Streamlit */
.stApp,.stApp :is(h1,h2,h3,h4,p,li,label,summary,[data-testid="stMetricValue"]),.kpi{color:#f1f5f9}
.stApp [data-testid="stCaptionContainer"],.stApp [data-testid="stCaptionContainer"] p,.stApp .muted{color:#b6c2d4;opacity:1}
.stApp :is(.stButton,.stDownloadButton,.stFormSubmitButton) button,.stApp [data-testid="stPopover"] button,
.stApp [data-baseweb="select"]>div,.stApp [data-baseweb="input"],.stApp [data-baseweb="base-input"],.stApp input,
.stApp [data-testid="stSelectbox"] div[role="group"],.stApp [data-testid="stExpander"] summary,
[data-testid="stPopoverBody"],[data-baseweb="popover"] :is(ul,li),[role="listbox"],[role="option"]{background-color:#141b2b;color:#f1f5f9;border-color:#334155}
[data-testid="stPopoverBody"] button{background:#1e293b;color:#f1f5f9}
[data-testid="stPopoverBody"] button p,[role="option"] *{color:#f1f5f9}
.stApp svg[data-baseweb="icon"]{fill:#f1f5f9}
.stApp .st-key-sim [data-testid="stPopover"] button{background:linear-gradient(90deg,#f59e0b,#f97316)}
.stApp .st-key-sim button :is(p,span,svg){color:#111}
.stApp .st-key-page label:has(input:checked) p{color:#38bdf8}
.st-key-page label div:has(+div [data-testid="stMarkdownContainer"]),
.st-key-page label div:has(+[data-testid="stMarkdownContainer"]){display:none}
.stApp .st-key-r_SOC button p{color:#38bdf8}
.stApp .st-key-r_OT button p{color:#fbbf24}
.stApp .st-key-r_CISO button p{color:#34d399}
.stApp .st-key-r_EXEC button p{color:#c084fc}
.st-key-page [role="radiogroup"]{gap:2px}.st-key-page [role="radiogroup"] label{padding:8px}.st-key-page label p{font-size:13px}
/* кнопки вибору статусу */
.stApp [data-testid="stButtonGroup"] button{background:#141b2b!important;border-color:#334155!important}
.stApp [data-testid="stButtonGroup"] button *{color:#f1f5f9!important}
.stApp [data-testid="stButtonGroup"] button:is([data-testid*="Active"],[aria-checked="true"],[aria-pressed="true"],[data-selected="true"]){background:#10273d!important;border-color:#38bdf8!important}
.stApp [data-testid="stButtonGroup"] button:is([data-testid*="Active"],[aria-checked="true"],[aria-pressed="true"],[data-selected="true"]) *{color:#38bdf8!important}
/* поле дати та завантаження файлу */
.stApp [data-testid="stDateInput"] :is(div[data-baseweb],div[role="group"]),.stApp [data-testid="stFileUploaderDropzone"]{background:#141b2b!important;color:#f1f5f9!important;border-color:#334155!important}
.stApp [data-testid="stDateInput"] :is(input,span,[role="spinbutton"],svg),.stApp [data-testid="stFileUploaderDropzone"] :is(span,small,div,svg){color:#f1f5f9!important}
.stApp [data-testid="stFileUploaderDropzone"] button{background:#10273d!important;border-color:#1e5a85!important;color:#f1f5f9!important}
/* багаторядкове поле та поле часу */
.stApp :is([data-testid="stTextArea"],[data-testid="stTimeInput"]) :is(div[data-baseweb],div[role="group"],textarea){background:#141b2b!important;border-color:#334155!important}
.stApp [data-testid="stTextArea"] textarea{color:#f1f5f9!important;-webkit-text-fill-color:#f1f5f9;caret-color:#f1f5f9}
.stApp [data-testid="stTimeInput"] :is(div,input,span,svg){color:#f1f5f9!important}
</style>"""


def header():
    roles = L.db()["roles"]
    st.markdown(CSS, unsafe_allow_html=True)
    brand, pick = st.columns([4, 1], vertical_alignment="center")
    brand.markdown('<div class="brand"><div class="logo">🛡️</div><div><b>«ВОЕ КіберЩит»</b> '
                   '<span class="muted">— Cyber Resilience Hub</span><span class="demo">ДЕМО / СИНТЕТИЧНІ ДАНІ</span>'
                   '<div class="muted">АТ «Вінницяобленерго»</div></div></div>', unsafe_allow_html=True)
    role = pick.selectbox("Роль", list(roles), format_func=lambda k: roles[k]["name"], key="role")
    st.caption(f"Фокус ролі: {roles[role]['focus']}")


def nav():
    icons = ["home", "inventory_2", "bar_chart", "warning", "verified_user", "language", "map", "school", "bug_report", "event", "timer", "bolt", "campaign", "shield"]
    count = L.metrics()["active"]

    def label(p):
        extra = f" :red-badge[{count}]" if p == L.PAGES[3] and count else ""
        return f":material/{icons[L.PAGES.index(p)]}: {p}{extra}"

    return st.radio("Модуль", L.PAGES, format_func=label, key="page",
                    horizontal=True, label_visibility="collapsed")


def set_role(key):
    st.session_state.role = key


def overview():
    d, m = L.db(), L.metrics()
    title, button = st.columns([4, 1], vertical_alignment="center")
    title.subheader("Огляд та Індекс кіберстійкості")
    title.caption("Агрегований стан IT, OT/SCADA та зовнішнього периметра АТ «Вінницяобленерго»")
    with button, st.container(key="sim"):
        with st.popover("⚡ Симулювати інцидент", width="stretch"):
            for kind, text in [("askoe", "Аномалія АСКОЕ (Critical)"), ("vpn", "Компрометація VPN (High)"),
                               ("phishing", "Фішинговий двійник (Medium)")]:
                st.button(text, on_click=L.simulate, args=(kind,), width="stretch")
    warn = any(("OT" in a["zone"] or "АСКОЕ" in a["zone"]) and a["status"] != "Норма" for a in d["assets"])
    ot = ("#fbbf24", "● Увага (АСКОЕ)") if warn else ("#34d399", "● Штатно")
    st.markdown(f"""<div class="kpis">
<div class="kpi">Індекс кіберстійкості<div class="row"><span class="v" style="color:#fbbf24">{m['score']}%</span><span class="muted">Покриття СУІБ: {m['coverage']}%</span></div><div class="bar"><div style="width:{m['score']}%"></div></div></div>
<div class="kpi">Активні інциденти<div class="row"><span class="v" style="color:#f87171">{m['active']}</span><span class="muted">Crit: {m['crit']} · High: {m['high']}</span></div><span class="muted">Ізольовано активів: {m['isolated']}</span></div>
<div class="kpi">Статус сегмента OT/SCADA<div class="v" style="color:{ot[0]};font-size:24px">{ot[1]}</div><span class="muted">Підстанції 110/35 кВ під пасивним моніторингом</span></div>
<div class="kpi">Зовнішній периметр / Фішинг<div class="row"><span class="v" style="color:#38bdf8">{m['phish']}</span><span class="muted">очікує блокування</span></div><span class="muted">Згадок про витоки: {d['leaksCount']}</span></div>
</div>""", unsafe_allow_html=True)
    with st.container(key="matrix"):
        st.markdown("**Матриця ролей у єдиній системі**")
        st.caption("Натисніть на роль, щоб перемкнути поточну")
        for key, r in d["roles"].items():
            a, b, c = st.columns([2, 5, 3], vertical_alignment="center")
            st.markdown(f"<style>.st-key-r_{key} button{{color:{COLORS[key]};border-color:{COLORS[key]}55;background:{COLORS[key]}18}}</style>",
                        unsafe_allow_html=True)
            a.button(r["name"], key=f"r_{key}", on_click=set_role, args=(key,))
            b.write(r["focus"])
            c.markdown(f"**{r['action']}**")
    st.caption(f"● Режим збору OT: пасивний · Індекс стійкості: {m['score']}% · Активні інциденти: {m['active']}")
