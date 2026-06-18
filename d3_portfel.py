"""Дашборд 3. Портфель проектов и договоры."""
import os, sys
import streamlit as st
import plotly.express as px

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from views._guard import require_login, brand_css, plotly_theme
import data_access as da

#st.set_page_config(page_title="3 · Портфель проектов", page_icon="📁", layout="wide")
brand_css()
require_login()

st.title("3. Портфель проектов")
st.caption("Распределение проектов по типам и заказчикам, ведущие проекты")

ty = da.portfolio_by_type()
cu = da.portfolio_by_customer(12)
c1, c2, c3 = st.columns(3)
c1.metric("Проектов всего", int(ty["projects"].sum()))
c2.metric("Инвестиционных",
          int(ty.loc[ty["project_type"] == "Инвестиционный", "projects"].sum()) if not ty.empty else 0)
c3.metric("Заказчиков (цехов/предприятий)", int(da.q(
    "SELECT COUNT(DISTINCT customer) v FROM dim_project WHERE customer<>''")["v"].iat[0]))

st.divider()
a, b = st.columns(2)
with a:
    fig = px.bar(ty, x="project_type", y="hours", color="project_type", text="projects",
                 color_discrete_map={"Операционный": "#5A7FB5", "Инвестиционный": "#E2231A"})
    fig.update_traces(texttemplate="%{text} проектов", textposition="outside")
    fig.update_layout(xaxis_title="", yaxis_title="чел.-ч", showlegend=False)
    st.plotly_chart(plotly_theme(fig, 420, "Загрузка по типам проектов"),
                    width='stretch')
with b:
    fig2 = px.bar(cu.sort_values("hours"), x="hours", y="customer", orientation="h")
    fig2.update_layout(xaxis_title="чел.-ч", yaxis_title="")
    st.plotly_chart(plotly_theme(fig2, 420, "Топ заказчиков по трудоёмкости"),
                    width='stretch')

st.divider()
st.subheader("Реестр ведущих проектов")
tp = da.top_projects(20).copy()
tp["hours"] = tp["hours"].round(0)
tp = tp.rename(columns={"business_code": "Бизнес-код", "name": "Наименование",
                        "division": "Дивизион", "project_type": "Тип проекта",
                        "hours": "Трудозатраты, чел.-ч"})
st.dataframe(tp[["Бизнес-код", "Наименование", "Тип проекта", "Трудозатраты, чел.-ч"]],
             width='stretch', hide_index=True)
