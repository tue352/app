"""Дашборд 4. Кадровые ресурсы."""
import os, sys
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from views._guard import require_login, brand_css, plotly_theme
import data_access as da

#st.set_page_config(page_title="4 · Кадровые ресурсы", page_icon="👥", layout="wide")
brand_css()
require_login()

st.title("4. Кадровые ресурсы")
st.caption("Численность персонала, движение кадров, структура по подразделениям")

hc = da.headcount_monthly().sort_values("period")
c1, c2, c3 = st.columns(3)
c1.metric("Среднесписочная численность", int(hc["headcount"].mean()))
c2.metric("Принято за период", int(hc["hired"].sum()))
c3.metric("Уволено за период", int(hc["dismissed"].sum()))

st.divider()
a, b = st.columns([3, 2])
with a:
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=hc["month_name"], y=hc["headcount"], mode="lines+markers",
                             name="Численность", line=dict(color="#1B2A4A", width=3)))
    fig.add_bar(name="Принято", x=hc["month_name"], y=hc["hired"], marker_color="#5A7FB5")
    fig.add_bar(name="Уволено", x=hc["month_name"], y=-hc["dismissed"], marker_color="#E2231A")
    fig.update_layout(barmode="relative", yaxis_title="чел.")
    st.plotly_chart(plotly_theme(fig, 400, "Динамика численности и движение кадров"),
                    width='stretch')
with b:
    dep = da.load_by_department().head(12)
    fig2 = px.bar(dep.sort_values("employees"), x="employees", y="department",
                  orientation="h")
    fig2.update_layout(xaxis_title="чел.", yaxis_title="")
    st.plotly_chart(plotly_theme(fig2, 400, "Численность по отделам"),
                    width='stretch')
