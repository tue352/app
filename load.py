"""
ETL-процесс подсистемы отчётности.

Извлекает данные из корпоративных выгрузок (Excel), приводит их к
унифицированному виду и загружает в хранилище по схеме «звезда».
Демонстрационные факты (бюджет, численность, выпуск документации)
синтезируются на основе фактических трудозатрат, чтобы дашборды были
наглядно заполнены до подключения соответствующих промышленных источников.
"""
import os
import sys
import warnings
import random
import datetime as dt

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from db.models import (  # noqa: E402
    engine, SessionLocal, init_db,
    DimPeriod, DimDepartment, DimProject, DimEmployee, DimKPI,
    FactTimesheet, FactBudget, FactHeadcount, FactDocumentOutput,
    AppUser, LoadLog,
)

warnings.filterwarnings("ignore")
DATA = os.path.join(os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))), "data")
random.seed(42)
np.random.seed(42)

MONTHS_RU = ["", "Январь", "Февраль", "Март", "Апрель", "Май", "Июнь",
             "Июль", "Август", "Сентябрь", "Октябрь", "Ноябрь", "Декабрь"]


def DEPT_BLOCK(c): return str(c).split(
    ".")[0] if isinstance(c, str) else "Прочее"


def log(session, source, rows, status="OK", message=""):
    session.add(LoadLog(source=source, rows=rows,
                status=status, message=message))


def extract_timesheet():
    """Извлечение и очистка фонда рабочего времени (табель)."""
    df = pd.read_excel(os.path.join(DATA, "frw.xlsx"), sheet_name="БД")
    cols = {
        "Период": "period",
        "01_ТАБЕЛЬНЫЙ_НОМЕР": "tab",
        "03_ИЦ_ОТДЕЛ": "dept",
        "02_ФИО": "fio",
        "05_ЗАКАЗЧИК": "customer",
        "05_КОД_ПРОЕКТА": "pcode",
        "04_НАЗВАНИЕ_ПРОЕКТА_ЗАДАЧИ": "pname",
        "05_НАПРАВЛЕНИЕ_ПРОЕКТА": "direction",
        "04_ФАКТИЧЕСКИЕ_ТРУДОЗАТРАТЫ": "hours",
        "Тип затрат": "cost_type",
        "02_ПРОЕКТНЫЙ_ПЕРСОНАЛ": "is_proj",
    }
    df = df[[c for c in cols if c in df.columns]].rename(columns=cols)
    df["hours"] = pd.to_numeric(df["hours"], errors="coerce").fillna(0)
    df = df[df["hours"] > 0].copy()
    df["period"] = pd.to_datetime(df["period"], errors="coerce")
    df = df.dropna(subset=["period", "dept", "fio"])
    df["dept"] = df["dept"].astype(str).str.strip()
    df["fio"] = df["fio"].astype(str).str.strip()
    df["direction"] = df["direction"].fillna("Прочее").astype(str)
    return df


def extract_projects():
    """Справочник проектов из листа 00_ПРОЕКТЫ_ДУП."""
    dup = pd.read_excel(os.path.join(DATA, "portfolio.xlsx"),
                        sheet_name="00_ПРОЕКТЫ_ДУП")
    dup = dup.rename(columns={
        "BusinessCode": "business_code", "ProjectName": "name",
        "Division": "division", "Company": "company",
        "PM": "pm", "CustomerName": "customer",
    })
    return dup


def run():
    init_db()
    s = SessionLocal()
    # очистка перед полной загрузкой
    for t in (FactTimesheet, FactBudget, FactHeadcount, FactDocumentOutput,
              DimEmployee, DimProject, DimDepartment, DimPeriod, DimKPI,
              AppUser, LoadLog):
        s.query(t).delete()
    s.commit()

    ts = extract_timesheet()
    proj_dim = extract_projects()

    # DimPeriod (дни + помесячно)
    dates = pd.to_datetime(ts["period"].dt.to_period(
        "M").dt.to_timestamp()).unique()
    period_map = {}
    for d in sorted(pd.to_datetime(dates)):
        p = DimPeriod(date=d.date(), year=d.year, quarter=(d.month - 1) // 3 + 1,
                      month=d.month, month_name=MONTHS_RU[d.month])
        s.add(p)
        s.flush()
        period_map[(d.year, d.month)] = p.id
    log(s, "DimPeriod", len(period_map))

    # DimDepartment
    dept_map = {}
    for code in sorted(ts["dept"].unique()):
        dd = DimDepartment(code=code, name=code, block=DEPT_BLOCK(code))
        s.add(dd)
        s.flush()
        dept_map[code] = dd.id
    log(s, "DimDepartment", len(dept_map))

    # DimProject
    # объединяем коды из табеля и справочника
    proj_lookup = {str(r.business_code).strip(): r for _, r in proj_dim.iterrows()
                   if pd.notna(r.business_code)}
    proj_map = {}
    direction_by_code = (ts.groupby("pcode")["direction"]
                         .agg(lambda x: x.mode().iat[0] if not x.mode().empty else "Прочее").to_dict())
    for pcode in ts["pcode"].dropna().astype(str).str.strip().unique():
        ref = proj_lookup.get(pcode)
        sample = ts[ts["pcode"].astype(str).str.strip() == pcode].iloc[0]
        direction = direction_by_code.get(sample["pcode"], "Прочее")
        ptype = "Инвестиционный" if direction == "ИД" else "Операционный"
        dp = DimProject(
            business_code=pcode,
            name=str(ref.name if ref is not None and pd.notna(
                ref.name) else sample.get("pname", pcode))[:400],
            division=(ref.division if ref is not None and pd.notna(
                ref.division) else "Сибирь"),
            company=(ref.company if ref is not None and pd.notna(
                ref.company) else None),
            direction=direction, project_type=ptype,
            customer=str(sample.get("customer", "")),
            pm=(str(ref.pm) if ref is not None and pd.notna(ref.pm) else None),
        )
        s.add(dp)
        s.flush()
        proj_map[pcode] = dp.id
    log(s, "DimProject", len(proj_map))

    # DimEmployee
    emp_map = {}
    emp_df = ts.groupby("fio").agg(tab=("tab", "first"),
                                   dept=("dept", "first")).reset_index()
    for _, r in emp_df.iterrows():
        e = DimEmployee(tab_number=str(r["tab"]), full_name=r["fio"],
                        department_id=dept_map.get(r["dept"]), is_project_staff=True)
        s.add(e)
        s.flush()
        emp_map[r["fio"]] = e.id
    log(s, "DimEmployee", len(emp_map))

    # FactTimesheet
    n = 0
    for _, r in ts.iterrows():
        pid = period_map.get((r["period"].year, r["period"].month))
        s.add(FactTimesheet(
            period_id=pid, employee_id=emp_map.get(r["fio"]),
            department_id=dept_map.get(r["dept"]),
            project_id=proj_map.get(str(r["pcode"]).strip()),
            work_date=r["period"].date(), hours=round(float(r["hours"]), 2),
            direction=r["direction"], cost_type=str(
                r.get("cost_type", ""))[:120],
        ))
        n += 1
        if n % 2000 == 0:
            s.flush()
    log(s, "FactTimesheet", n)

    # Демонстрационные факты на базе реальных трудозатрат
    monthly = ts.assign(ym=ts["period"].dt.to_period(
        "M")).groupby("ym")["hours"].sum()
    rate = 1250  # условная ставка себестоимости чел.-ч, руб.
    for ym, h in monthly.items():
        pid = period_map[(ym.year, ym.month)]
        # бюджет: ФОТ пропорционален часам, прочее — доли
        fot_plan = float(h) * rate
        for item, share, dev in [("ФОТ", 1.0, 0.04), ("ИТ", 0.12, 0.08),
                                 ("АХО", 0.07, 0.05), ("Аренда", 0.05, 0.0)]:
            plan = fot_plan * share
            s.add(FactBudget(period_id=pid, item=item,
                             plan_amount=round(plan, 2),
                             fact_amount=round(plan * (1 + np.random.uniform(-dev, dev)), 2)))
        # выпуск документации
        for direction, k in [("ОД", 0.55), ("ИД", 0.30), ("Сметы", 0.15)]:
            s.add(FactDocumentOutput(period_id=pid, direction=direction,
                                     sheets=round(float(h) * k / 8, 1),
                                     sets=int(h * k / 220)))
    # численность по отделам (по числу уникальных сотрудников, отметивших часы)
    head = (ts.assign(ym=ts["period"].dt.to_period("M"))
            .groupby(["ym", "dept"])["fio"].nunique())
    base_done = set()
    for (ym, dept), cnt in head.items():
        pid = period_map[(ym.year, ym.month)]
        first = dept not in base_done
        base_done.add(dept)
        s.add(FactHeadcount(period_id=pid, department_id=dept_map.get(dept),
                            headcount=int(cnt),
                            hired=int(np.random.poisson(0.4)
                                      ) if not first else 0,
                            dismissed=int(np.random.poisson(0.3)) if not first else 0))

    # DimKPI
    for code, name, unit, formula, target in [
        ("LOAD", "Загрузка ИЦС", "чел.-ч", "СУММА(факт. трудозатрат)", None),
        ("DEV", "Отклонение план/факт", "%", "(факт-план)/план*100", 5),
        ("PROD", "Выпуск ОД на сотрудника", "лист/чел.", "листы/ССЧ", None),
        ("BUDV", "Исполнение бюджета", "%", "факт/план*100", 100),
        ("RATE", "Ставка себестоимости чел.-ч", "руб.", "затраты/часы", 1250),
    ]:
        s.add(DimKPI(code=code, name=name, unit=unit,
              formula=formula, target=target))

    # Пользователи (роли) -
    from hashlib import sha256
    def h(p): return sha256(p.encode()).hexdigest()
    for login, fn, role, dept in [
        ("admin", "Администратор системы", "admin", None),
        ("manager", "Менеджер по отчётности", "manager", None),
        ("head_aso", "Начальник отдела ИЦС.АСО", "head", "ИЦС.АСО"),
        ("director", "Директор филиала", "director", None),
        ("viewer", "Пользователь (просмотр)", "viewer", None),
    ]:
        s.add(AppUser(login=login, full_name=fn, role=role,
                      department_code=dept, password_hash=h(login + "123")))

    s.commit()
    # сводка
    print("Загрузка завершена.")
    print(f"  Периодов:      {len(period_map)}")
    print(f"  Отделов:       {len(dept_map)}")
    print(f"  Проектов:      {len(proj_map)}")
    print(f"  Сотрудников:   {len(emp_map)}")
    print(f"  Записей табеля:{n}")
    s.close()


if __name__ == "__main__":
    run()
