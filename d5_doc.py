"""Дашборд 5. Движение документации и S-кривая прогресса."""
import os, sys
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from views._guard import require_login, brand_css, plotly_theme
import data_access as da

#st.set_page_config(page_title="5 · Движение документации", page_icon="📑", layout="wide")
brand_css()
require_login()

st.title("5. Движение документации (S-кривая)")
st.caption("Плановый и фактический выпуск документации, накопительная S-кривая прогресса")

doc = da.doc_output_monthly().sort_values("period")
order = doc.drop_duplicates("period")["month_name"].tolist()
total_sheets = doc["sheets"].sum()
total_sets = doc["sets"].sum()
c1, c2, c3 = st.columns(3)
c1.metric("Выпущено листов А1", f"{total_sheets:,.0f}".replace(",", " "))
c2.metric("Комплектов документации", int(total_sets))
c3.metric("Направлений", doc["direction"].nunique())

st.divider()
a, b = st.columns(2)
with a:
    piv = doc.pivot_table(index="month_name", columns="direction", values="sheets",
                          aggfunc="sum", sort=False).reindex(order).fillna(0)
    fig = go.Figure()
    for col in piv.columns:
        fig.add_bar(name=col, x=piv.index, y=piv[col])
    fig.update_layout(barmode="stack", yaxis_title="листов А1")
    st.plotly_chart(plotly_theme(fig, 400, "Выпуск документации по месяцам"),
                    width='stretch')
with b:
    # S-кривая: накопительный факт против плана (план = равномерное освоение)
    monthly = doc.groupby(["period", "month_name"], as_index=False)["sheets"].sum().sort_values("period")
    monthly["накоп_факт"] = monthly["sheets"].cumsum()
    grand = monthly["накоп_факт"].iloc[-1]
    n = len(monthly)
    monthly["накоп_план"] = [grand * (i + 1) / n for i in range(n)]
    fig2 = go.Figure()
    fig2.add_trace(go.Scatter(x=monthly["month_name"], y=monthly["накоп_план"],
                              name="План (накоп.)", mode="lines",
                              line=dict(color="#7A8B99", dash="dash", width=2)))
    fig2.add_trace(go.Scatter(x=monthly["month_name"], y=monthly["накоп_факт"],
                              name="Факт (накоп.)", mode="lines+markers",
                              line=dict(color="#E2231A", width=3),
                              fill="tonexty", fillcolor="rgba(226,35,26,0.08)"))
    fig2.update_layout(yaxis_title="листов А1 (накопительно)")
    st.plotly_chart(plotly_theme(fig2, 400, "S-кривая освоения документации"),
                    width='stretch')
