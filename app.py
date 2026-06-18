"""

Подсистема отчётности предприятия «ЕвразИнжиниринг».
Главный модуль: авторизация, ролевая модель, навигация (st.navigation).
Технологии: Python, Streamlit, PostgreSQL/SQLite, Plotly.
"""
from sqlalchemy.orm import Session
from db.models import engine, AppUser
import os
import sys
from hashlib import sha256
import streamlit as st

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

st.set_page_config(page_title="ЕвразИнжиниринг · Подсистема отчётности",
                   page_icon="📊", layout="wide", initial_sidebar_state="expanded")

BRAND = "#E2231A"
DARK = "#1B2A4A"
st.markdown(f"""
<style>
.block-container {{ padding-top: 1.4rem; max-width: 1500px; }}
h1, h2, h3 {{ color: {DARK}; }}
[data-testid="stMetricValue"] {{ color: {DARK}; font-weight: 700; }}
section[data-testid="stSidebar"] {{ background: {DARK}; }}
section[data-testid="stSidebar"] * {{ color: #EAEFF7 !important; }}
.app-title {{ font-size: 1.05rem; font-weight: 700; color:#fff;
  border-left: 5px solid {BRAND}; padding-left: 10px; line-height:1.25; }}
.stButton>button {{ background: {BRAND}; color:#fff; border:none; border-radius:6px; }}
.badge {{ background:{BRAND}; color:#fff; padding:2px 10px; border-radius:12px; font-size:.8rem; }}
</style>
""", unsafe_allow_html=True)

ROLES = {
    "admin": "Администратор",
    "manager": "Менеджер по отчётности",
    "head": "Начальник отдела",
    "director": "Директор филиала",
    "viewer": "Пользователь (просмотр)",
}


def check_login(login, password):
    with Session(engine) as s:
        u = s.query(AppUser).filter(AppUser.login == login).first()
        if u and u.password_hash == sha256(password.encode()).hexdigest():
            return dict(login=u.login, name=u.full_name, role=u.role,
                        dept=u.department_code)
    return None


def login_form():
    st.markdown("## 📊 Подсистема отчётности «ЕвразИнжиниринг»")
    st.caption("Авторизация пользователя")
    c1, c2, c3 = st.columns([1, 1, 1])
    with c2:
        with st.form("login"):
            login = st.text_input("Логин", value="manager")
            pwd = st.text_input("Пароль", type="password", value="manager123")
            ok = st.form_submit_button("Войти", width='stretch')
        st.info("Демо-доступы: admin / manager / head_aso / director / viewer  "
                "(пароль = логин + «123»)")
    if ok:
        user = check_login(login, pwd)
        if user:
            st.session_state["user"] = user
            st.rerun()
        else:
            st.error("Неверный логин или пароль")


def show_sidebar_user(user):
    with st.sidebar:
        st.markdown('<div class="app-title">ЕВРАЗ · Инжиниринговый центр<br>'
                    'Подсистема отчётности</div>', unsafe_allow_html=True)
        st.write("")
        st.markdown(f"**{user['name']}**")
        st.markdown(f"<span class='badge'>{ROLES.get(user['role'], user['role'])}</span>",
                    unsafe_allow_html=True)
        if user.get("dept"):
            st.caption(f"Область видимости: {user['dept']}")
        st.divider()
        if st.button("Выйти", width='stretch'):
            st.session_state.pop("user", None)
            st.rerun()


# Точка входа
if "user" not in st.session_state:
    login_form()
    st.stop()

user = st.session_state["user"]
show_sidebar_user(user)

pages = [
    st.Page("views/d0_overview.py", title="Обзор", icon="🏠", default=True),
    st.Page("views/d1_status.py", title="1. Статус центра", icon="📈"),
    st.Page("views/d2_trud.py", title="2. Трудозатраты (ФРВ)", icon="⏱️"),
    st.Page("views/d3_portfel.py", title="3. Портфель проектов", icon="📁"),
    st.Page("views/d4_kadry.py", title="4. Кадровые ресурсы", icon="👥"),
    st.Page("views/d5_doc.py", title="5. Движение документации", icon="📑"),
]
nav = st.navigation(pages, position="sidebar")
nav.run()
