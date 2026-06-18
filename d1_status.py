"""Дашборд 1. Статус деятельности инжинирингового центра (обзорный)."""
import os, sys
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from views._guard import require_login, brand_css, plotly_theme, BRAND, DARK
import data_access as da

#st.set_page_config(page_title="1 · Статус центра", page_icon="📈", layout="wide")
brand_css()
user = require_login()

st.title("1. Статус деятельности центра")
st.caption("Обзорная панель ключевых показателей инжинирингового центра за отчётный период")

k = da.kpi_totals()
c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Загрузка, чел.-ч", f"{k['hours']:,.0f}".replace(",", " "))
c2.metric("Сотрудников", k["employees"])
c3.metric("Проектов в работе", k["projects"])
c4.metric("Бюджет (факт), млн ₽", f"{k['budget_fact']/1e6:,.1f}".replace(",", " "))
c5.metric("Отклонение бюджета", f"{k['budget_dev']:+.1f}%",
          delta=f"{k['budget_dev']:+.1f}%", delta_color="inverse")

st.divider()
left, right = st.columns([3, 2])

with left:
    df = da.timesheet_monthly()
    piv = df.pivot_table(index="month_name", columns="direction", values="hours",
                         aggfunc="sum", sort=False).fillna(0)
    order = df.drop_duplicates("period").sort_values("period")["month_name"].tolist()
    piv = piv.reindex(order)
    fig = go.Figure()
    for col in piv.columns:
        fig.add_bar(name=col, x=piv.index, y=piv[col])
    fig.update_layout(barmode="stack", yaxis_title="чел.-ч")
    st.plotly_chart(plotly_theme(fig, 400, "Динамика трудозатрат по направлениям"),
                    width='stretch')

with right:
    dv = da.portfolio_by_type()
    fig2 = px.pie(dv, names="project_type", values="hours", hole=0.55,
                  color="project_type",
                  color_discrete_map={"Операционный": "#5A7FB5",
                                      "Инвестиционный": "#E2231A"})
    fig2.update_traces(textposition="inside", textinfo="percent+label")
    st.plotly_chart(plotly_theme(fig2, 400, "Структура загрузки по типам проектов"),
                    width='stretch')

st.divider()
b1, b2 = st.columns(2)
with b1:
    dep = da.load_by_department().head(10)
    fig3 = px.bar(dep, x="hours", y="department", orientation="h")
    fig3.update_layout(yaxis=dict(autorange="reversed"), xaxis_title="чел.-ч",
                       yaxis_title="")
    st.plotly_chart(plotly_theme(fig3, 380, "Загрузка по отделам (топ-10)"),
                    width='stretch')
with b2:
    bud = da.budget_monthly()
    bm = bud.groupby(["month_name", "period"], as_index=False).agg(
        plan=("plan", "sum"), fact=("fact", "sum")).sort_values("period")
    fig4 = go.Figure()
    fig4.add_bar(name="План", x=bm["month_name"], y=bm["plan"]/1e6)
    fig4.add_bar(name="Факт", x=bm["month_name"], y=bm["fact"]/1e6)
    fig4.update_layout(barmode="group", yaxis_title="млн ₽")
    st.plotly_chart(plotly_theme(fig4, 380, "Бюджет затрат: план / факт"),
                    width='stretch')
