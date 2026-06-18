"""Дашборд 2. Трудозатраты (фонд рабочего времени)."""
import os, sys
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from views._guard import require_login, brand_css, plotly_theme
import data_access as da

#st.set_page_config(page_title="2 · Трудозатраты", page_icon="⏱️", layout="wide")
brand_css()
user = require_login()

st.title("2. Трудозатраты (ФРВ)")
st.caption("Анализ фактических трудозатрат по направлениям, отделам и проектам")

deps = da.departments()
# ролевое ограничение области видимости
if user.get("dept"):
    deps = deps[deps["code"] == user["dept"]]
    default_dep = [user["dept"]]
else:
    default_dep = []

f1, f2 = st.columns(2)
with f1:
    chosen = st.multiselect("Отделы (пусто = все)", deps["code"].tolist(),
                            default=default_dep)
with f2:
    dirs = st.multiselect("Направление", ["ОД", "ИД", "Сметы", "Прочее"], default=[])

dep_filter = chosen or (deps["code"].tolist() if user.get("dept") else None)
df = da.timesheet_monthly(dept_codes=dep_filter, directions=dirs or None)

total = df["hours"].sum()
c1, c2, c3 = st.columns(3)
c1.metric("Всего трудозатрат, чел.-ч", f"{total:,.0f}".replace(",", " "))
c2.metric("Среднемесячно, чел.-ч",
          f"{df.groupby('period')['hours'].sum().mean():,.0f}".replace(",", " "))
od = df[df["direction"] == "ОД"]["hours"].sum()
c3.metric("Доля ОД", f"{(od/total*100 if total else 0):.0f}%")

st.divider()
order = df.drop_duplicates("period").sort_values("period")["month_name"].tolist()
piv = df.pivot_table(index="month_name", columns="direction", values="hours",
                     aggfunc="sum", sort=False).reindex(order).fillna(0)
fig = go.Figure()
for col in piv.columns:
    fig.add_trace(go.Scatter(x=piv.index, y=piv[col], stackgroup="one",
                             name=col, mode="lines"))
fig.update_layout(yaxis_title="чел.-ч")
st.plotly_chart(plotly_theme(fig, 400, "Трудозатраты по месяцам (накопительно по направлениям)"),
                width='stretch')

g1, g2 = st.columns(2)
with g1:
    dep = da.load_by_department(dept_codes=dep_filter)
    fig2 = px.bar(dep, x="department", y="hours")
    fig2.update_layout(xaxis_title="", yaxis_title="чел.-ч", xaxis_tickangle=-45)
    st.plotly_chart(plotly_theme(fig2, 380, "Трудозатраты по отделам"),
                    width='stretch')
with g2:
    dep2 = da.load_by_department(dept_codes=dep_filter).copy()
    dep2["на сотрудника"] = (dep2["hours"] / dep2["employees"]).round(0)
    fig3 = px.bar(dep2.sort_values("на сотрудника", ascending=False),
                  x="department", y="на сотрудника")
    fig3.update_layout(xaxis_title="", yaxis_title="чел.-ч / чел.", xaxis_tickangle=-45)
    st.plotly_chart(plotly_theme(fig3, 380, "Трудозатраты на одного сотрудника"),
                    width='stretch')

st.divider()
st.subheader("Топ проектов по трудоёмкости")
tp = da.top_projects(15).copy()
tp["hours"] = tp["hours"].round(0)
tp = tp.rename(columns={"business_code": "Бизнес-код", "name": "Проект",
                        "division": "Дивизион", "project_type": "Тип",
                        "hours": "Трудозатраты, чел.-ч"})
st.dataframe(tp, width='stretch', hide_index=True)
