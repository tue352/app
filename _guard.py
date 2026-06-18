import os, sys
import streamlit as st
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

BRAND = "#E2231A"; DARK = "#1B2A4A"
PALETTE = ["#E2231A", "#1B2A4A", "#5A7FB5", "#F2A900", "#7A8B99", "#9C2A2A", "#3E5C8A"]

def require_login():
    if "user" not in st.session_state:
        st.warning("Пожалуйста, авторизуйтесь на главной странице.")
        st.stop()
    return st.session_state["user"]

def brand_css():
    st.markdown(f"""<style>
    .block-container {{ padding-top: 1.3rem; max-width: 1500px; }}
    h1,h2,h3 {{ color:{DARK}; }}
    [data-testid="stMetricValue"] {{ color:{DARK}; font-weight:700; }}
    section[data-testid="stSidebar"] {{ background:{DARK}; }}
    section[data-testid="stSidebar"] * {{ color:#EAEFF7 !important; }}
    </style>""", unsafe_allow_html=True)

def plotly_theme(fig, height=380, title=None):
    fig.update_layout(template="plotly_white", height=height,
        title=dict(text=title, font=dict(color=DARK, size=16)) if title else None,
        margin=dict(l=10, r=10, t=50 if title else 20, b=10),
        legend=dict(orientation="h", y=-0.18), font=dict(family="Georgia, serif"),
        colorway=PALETTE)
    return fig
