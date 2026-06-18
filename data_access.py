"""
Уровень бизнес-логики: доступ к данным и расчёт производных показателей.
Запросы выполняются к хранилищу через SQLAlchemy; результаты кэшируются
средствами Streamlit для обеспечения требуемого времени отклика.
"""
import os
import sys
import pandas as pd
import streamlit as st

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from db.models import engine  # noqa: E402


@st.cache_data(ttl=600)
def q(sql: str) -> pd.DataFrame:
    """Выполнить SQL-запрос к хранилищу и вернуть DataFrame (с кэшированием)."""
    with engine.connect() as c:
        return pd.read_sql(sql, c)


def periods():
    return q("SELECT id, date, year, quarter, month, month_name FROM dim_period ORDER BY date")


def departments():
    return q("SELECT id, code, name, block FROM dim_department ORDER BY code")


# ----------------------- Производные показатели -----------------------------
def timesheet_monthly(dept_codes=None, directions=None):
    """Трудозатраты по месяцам с разбивкой по направлению."""
    where = "1=1"
    if dept_codes:
        lst = ",".join("'" + d.replace("'", "") + "'" for d in dept_codes)
        where += f" AND d.code IN ({lst})"
    if directions:
        lst = ",".join("'" + x.replace("'", "") + "'" for x in directions)
        where += f" AND f.direction IN ({lst})"
    return q(f"""
        SELECT p.date AS period, p.month_name, f.direction,
               SUM(f.hours) AS hours
        FROM fact_timesheet f
        JOIN dim_period p ON p.id = f.period_id
        JOIN dim_department d ON d.id = f.department_id
        WHERE {where}
        GROUP BY p.date, p.month_name, f.direction
        ORDER BY p.date
    """)


def load_by_department(dept_codes=None):
    where = "1=1"
    if dept_codes:
        lst = ",".join("'" + d.replace("'", "") + "'" for d in dept_codes)
        where += f" AND d.code IN ({lst})"
    return q(f"""
        SELECT d.code AS department, SUM(f.hours) AS hours,
               COUNT(DISTINCT f.employee_id) AS employees
        FROM fact_timesheet f
        JOIN dim_department d ON d.id = f.department_id
        WHERE {where}
        GROUP BY d.code ORDER BY hours DESC
    """)


def top_projects(limit=15):
    return q(f"""
        SELECT pr.business_code, pr.name, pr.division, pr.project_type,
               SUM(f.hours) AS hours
        FROM fact_timesheet f
        JOIN dim_project pr ON pr.id = f.project_id
        GROUP BY pr.business_code, pr.name, pr.division, pr.project_type
        ORDER BY hours DESC LIMIT {limit}
    """)


def portfolio_by_type():
    return q("""
        SELECT pr.project_type, COUNT(DISTINCT pr.id) AS projects, SUM(f.hours) AS hours
        FROM fact_timesheet f JOIN dim_project pr ON pr.id = f.project_id
        WHERE pr.project_type IS NOT NULL
        GROUP BY pr.project_type ORDER BY hours DESC
    """)


def portfolio_by_customer(limit=12):
    return q(f"""
        SELECT pr.customer, COUNT(DISTINCT pr.id) AS projects, SUM(f.hours) AS hours
        FROM fact_timesheet f JOIN dim_project pr ON pr.id = f.project_id
        WHERE pr.customer IS NOT NULL AND pr.customer <> ''
        GROUP BY pr.customer ORDER BY hours DESC LIMIT {limit}
    """)


def budget_monthly():
    return q("""
        SELECT p.date AS period, p.month_name, b.item,
               SUM(b.plan_amount) AS plan, SUM(b.fact_amount) AS fact
        FROM fact_budget b JOIN dim_period p ON p.id = b.period_id
        GROUP BY p.date, p.month_name, b.item ORDER BY p.date
    """)


def headcount_monthly():
    return q("""
        SELECT p.date AS period, p.month_name,
               SUM(h.headcount) AS headcount,
               SUM(h.hired) AS hired, SUM(h.dismissed) AS dismissed
        FROM fact_headcount h JOIN dim_period p ON p.id = h.period_id
        GROUP BY p.date, p.month_name ORDER BY p.date
    """)


def doc_output_monthly():
    return q("""
        SELECT p.date AS period, p.month_name, o.direction,
               SUM(o.sheets) AS sheets, SUM(o.sets) AS sets
        FROM fact_document_output o JOIN dim_period p ON p.id = o.period_id
        GROUP BY p.date, p.month_name, o.direction ORDER BY p.date
    """)


def kpi_totals():
    """Сводные KPI для верхней панели обзорного дашборда."""
    h = q("SELECT SUM(hours) v FROM fact_timesheet")["v"].iat[0] or 0
    emp = q("SELECT COUNT(*) v FROM dim_employee")["v"].iat[0] or 0
    proj = q("SELECT COUNT(*) v FROM dim_project")["v"].iat[0] or 0
    b = q("SELECT SUM(plan) p, SUM(fact) f FROM (SELECT SUM(plan_amount) plan, SUM(fact_amount) fact FROM fact_budget)")
    plan = b["p"].iat[0] or 0
    fact = b["f"].iat[0] or 0
    dev = (fact - plan) / plan * 100 if plan else 0
    return dict(hours=float(h), employees=int(emp), projects=int(proj),
                budget_fact=float(fact), budget_dev=float(dev))
