"""
Генерация изображений дашбордов подсистемы отчётности для пояснительной записки.
Скриншоты строятся из реальных данных хранилища и воспроизводят макет
веб-приложения (боковая панель, шапка, KPI-карточки, графики Plotly-палитры).
"""
from db.models import engine
from matplotlib.patches import FancyBboxPatch, Rectangle
import matplotlib.pyplot as plt
import os
import sys
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

plt.rcParams["font.family"] = "DejaVu Sans"
plt.rcParams["axes.edgecolor"] = "#D9DEE8"
plt.rcParams["axes.grid"] = True
plt.rcParams["grid.color"] = "#EAEDF3"
plt.rcParams["axes.axisbelow"] = True

BRAND = "#E2231A"
DARK = "#1B2A4A"
PALETTE = ["#E2231A", "#1B2A4A", "#5A7FB5",
           "#F2A900", "#7A8B99", "#9C2A2A", "#3E5C8A"]
ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")
os.makedirs(ASSETS, exist_ok=True)


def Q(sql):
    with engine.connect() as c:
        return pd.read_sql(sql, c)


# Каркас «скриншота»
def make_canvas(title, subtitle, role="Менеджер по отчётности", active=1):
    fig = plt.figure(figsize=(14.2, 8.6), dpi=130)
    fig.patch.set_facecolor("white")
    tf = fig.transFigure

    # боковая панель
    fig.patches.append(
        Rectangle((0, 0), 0.165, 1, transform=tf, color=DARK, zorder=0))
    fig.text(0.012, 0.95, "ЕВРАЗ · Инжиниринговый\nцентр", color="white",
             fontsize=12, fontweight="bold", va="top")
    fig.patches.append(Rectangle((0.012, 0.905), 0.10,
                       0.006, transform=tf, color=BRAND))
    fig.text(0.012, 0.885, "Подсистема отчётности",
             color="#C7D2E5", fontsize=9, va="top")
    menu = ["1. Статус центра", "2. Трудозатраты (ФРВ)", "3. Портфель проектов",
            "4. Кадровые ресурсы", "5. Движение документации"]
    for i, m in enumerate(menu):
        y = 0.80 - i * 0.052
        if i + 1 == active:
            fig.patches.append(Rectangle((0, y - 0.012), 0.165, 0.044, transform=tf,
                                         color="#27406B", zorder=0))
            fig.patches.append(Rectangle((0, y - 0.012), 0.005, 0.044, transform=tf,
                                         color=BRAND, zorder=1))
        fig.text(0.018, y + 0.008, m, color="white" if i + 1 == active else "#AFC0DA",
                 fontsize=9.2, va="center",
                 fontweight="bold" if i + 1 == active else "normal")
    fig.text(0.012, 0.10, role, color="#C7D2E5", fontsize=8.5, va="center")
    fig.patches.append(FancyBboxPatch((0.012, 0.05), 0.07, 0.032,
                       boxstyle="round,pad=0.005,rounding_size=0.012",
                       transform=tf, color=BRAND, zorder=1))
    fig.text(0.047, 0.066, "роль", color="white",
             fontsize=8, ha="center", va="center")

    # шапка контента
    fig.text(0.185, 0.95, title, color=DARK,
             fontsize=18, fontweight="bold", va="top")
    fig.text(0.185, 0.905, subtitle, color="#5A6B82", fontsize=10.5, va="top")
    fig.patches.append(Rectangle((0.185, 0.870), 0.10,
                       0.004, transform=tf, color=BRAND))
    return fig


def kpi_cards(fig, cards, y=0.80, h=0.085):
    """cards: list of (value, label). Размещает карточки в ряд."""
    n = len(cards)
    x0, xw = 0.185, 0.80
    gap = 0.012
    cw = (xw - gap * (n - 1)) / n
    for i, (val, lab) in enumerate(cards):
        x = x0 + i * (cw + gap)
        fig.patches.append(FancyBboxPatch((x, y - h), cw, h,
                           boxstyle="round,pad=0.004,rounding_size=0.01",
                           transform=fig.transFigure, facecolor="#F7F9FC",
                           edgecolor="#E1E7F0", linewidth=1, zorder=1))
        fig.text(x + 0.012, y - 0.022, str(val), color=DARK, fontsize=16,
                 fontweight="bold", va="center")
        fig.text(x + 0.012, y - 0.060, lab,
                 color="#6B7A90", fontsize=8.8, va="center")
    return y - h


def style_ax(ax, title=None):
    if title:
        ax.set_title(title, color=DARK, fontsize=11.5,
                     fontweight="bold", loc="left", pad=8)
    for sp in ["top", "right"]:
        ax.spines[sp].set_visible(False)
    ax.tick_params(colors="#5A6B82", labelsize=8.5)
    return ax


def spc(v):
    return f"{v:,.0f}".replace(",", " ")


# Данные
MONTH_ORDER = Q("SELECT month_name FROM dim_period ORDER BY date")[
    "month_name"].tolist()


def add_axes(fig, rect):
    ax = fig.add_axes(rect)
    ax.set_facecolor("white")
    return ax


# ДАШБОРД 1
def dash1():
    fig = make_canvas("1. Статус деятельности центра",
                      "Обзорная панель ключевых показателей за отчётный период (январь–сентябрь 2025)",
                      active=1)
    tot = Q("SELECT SUM(hours) h, COUNT(DISTINCT employee_id) e FROM fact_timesheet")
    proj = Q("SELECT COUNT(*) c FROM dim_project")["c"].iat[0]
    bud = Q("SELECT SUM(plan_amount) p, SUM(fact_amount) f FROM fact_budget")
    dev = (bud["f"].iat[0] - bud["p"].iat[0]) / bud["p"].iat[0] * 100
    kpi_cards(fig, [(spc(tot["h"].iat[0]), "Загрузка, чел.-ч"),
                    (int(tot["e"].iat[0]), "Сотрудников"),
                    (int(proj), "Проектов в работе"),
                    (f"{bud['f'].iat[0]/1e6:.1f}", "Бюджет факт, млн ₽"),
                    (f"{dev:+.1f}%", "Откл. бюджета")])

    # график 1: стек трудозатрат по направлениям
    ts = Q("""SELECT p.month_name, f.direction, SUM(f.hours) h
              FROM fact_timesheet f JOIN dim_period p ON p.id=f.period_id
              GROUP BY p.month_name, f.direction""")
    piv = ts.pivot_table(index="month_name", columns="direction", values="h",
                         aggfunc="sum").reindex(MONTH_ORDER).fillna(0)
    ax1 = style_ax(add_axes(fig, [0.215, 0.40, 0.43, 0.27]),
                   "Динамика трудозатрат по направлениям")
    bottom = np.zeros(len(piv))
    for i, col in enumerate(piv.columns):
        ax1.bar(piv.index, piv[col], bottom=bottom,
                label=col, color=PALETTE[i % len(PALETTE)])
        bottom += piv[col].values
    ax1.set_ylabel("чел.-ч", fontsize=9)
    ax1.legend(fontsize=8, ncol=4, loc="upper center", bbox_to_anchor=(0.5, -0.12),
               frameon=False)
    ax1.set_xticklabels(piv.index, rotation=30, ha="right")

    # график 2: пирог по типам проектов
    ty = Q("""SELECT pr.project_type t, SUM(f.hours) h FROM fact_timesheet f
              JOIN dim_project pr ON pr.id=f.project_id GROUP BY pr.project_type""")
    ax2 = add_axes(fig, [0.70, 0.40, 0.27, 0.27])
    ax2.set_title("Структура по типам проектов", color=DARK, fontsize=11.5,
                  fontweight="bold", loc="left", pad=8)
    ax2.pie(ty["h"], labels=ty["t"], autopct="%1.0f%%", startangle=90,
            colors=["#5A7FB5", "#E2231A"], wedgeprops=dict(width=0.42),
            textprops=dict(fontsize=9, color=DARK))

    # график 3: загрузка по отделам (топ-10)
    dep = Q("""SELECT d.code dep, SUM(f.hours) h FROM fact_timesheet f
               JOIN dim_department d ON d.id=f.department_id
               GROUP BY d.code ORDER BY h DESC LIMIT 10""")
    ax3 = style_ax(add_axes(fig, [0.215, 0.06, 0.33, 0.24]),
                   "Загрузка по отделам (топ-10)")
    ax3.barh(dep["dep"][::-1], dep["h"][::-1], color=PALETTE[2])
    ax3.set_xlabel("чел.-ч", fontsize=9)

    # график 4: бюджет план/факт
    bm = Q("""SELECT p.month_name, SUM(b.plan_amount) p, SUM(b.fact_amount) f
              FROM fact_budget b JOIN dim_period p ON p.id=b.period_id
              GROUP BY p.month_name""").set_index("month_name").reindex(MONTH_ORDER)
    ax4 = style_ax(
        add_axes(fig, [0.61, 0.06, 0.36, 0.24]), "Бюджет затрат: план / факт")
    x = np.arange(len(bm))
    w = 0.38
    ax4.bar(x - w/2, bm["p"]/1e6, w, label="План", color="#1B2A4A")
    ax4.bar(x + w/2, bm["f"]/1e6, w, label="Факт", color=BRAND)
    ax4.set_xticks(x)
    ax4.set_xticklabels(bm.index, rotation=30, ha="right")
    ax4.set_ylabel("млн ₽", fontsize=9)
    ax4.legend(fontsize=8, frameon=False)
    fig.savefig(os.path.join(ASSETS, "dashboard1.png"),
                facecolor="white", bbox_inches=None)
    plt.close(fig)


# ДАШБОРД 2
def dash2():
    fig = make_canvas("2. Трудозатраты (ФРВ)",
                      "Анализ фактических трудозатрат по направлениям, отделам и проектам",
                      active=2)
    tot = Q("SELECT SUM(hours) h FROM fact_timesheet")["h"].iat[0]
    od = Q("SELECT SUM(hours) h FROM fact_timesheet WHERE direction='ОД'")[
        "h"].iat[0]
    mm = Q("""SELECT p.date, SUM(f.hours) h FROM fact_timesheet f
              JOIN dim_period p ON p.id=f.period_id GROUP BY p.date""")["h"].mean()
    kpi_cards(fig, [(spc(tot), "Всего трудозатрат, чел.-ч"),
                    (spc(mm), "Среднемесячно, чел.-ч"),
                    (f"{od/tot*100:.0f}%", "Доля ОД"),
                    (Q("SELECT COUNT(*) c FROM dim_employee")["c"].iat[0], "Сотрудников")],
              y=0.80, h=0.085)

    ts = Q("""SELECT p.month_name, f.direction, SUM(f.hours) h FROM fact_timesheet f
              JOIN dim_period p ON p.id=f.period_id GROUP BY p.month_name, f.direction""")
    piv = ts.pivot_table(index="month_name", columns="direction", values="h",
                         aggfunc="sum").reindex(MONTH_ORDER).fillna(0)
    ax1 = style_ax(add_axes(fig, [0.215, 0.40, 0.745, 0.27]),
                   "Трудозатраты по месяцам (накопительно по направлениям)")
    ax1.stackplot(range(len(piv)), [piv[c].values for c in piv.columns],
                  labels=list(piv.columns), colors=PALETTE[:len(piv.columns)], alpha=0.9)
    ax1.set_xticks(range(len(piv)))
    ax1.set_xticklabels(piv.index, rotation=20)
    ax1.set_ylabel("чел.-ч", fontsize=9)
    ax1.legend(fontsize=8, ncol=4, loc="upper left", frameon=False)

    dep = Q("""SELECT d.code dep, SUM(f.hours) h, COUNT(DISTINCT f.employee_id) e
               FROM fact_timesheet f JOIN dim_department d ON d.id=f.department_id
               GROUP BY d.code ORDER BY h DESC""")
    ax2 = style_ax(
        add_axes(fig, [0.215, 0.06, 0.34, 0.24]), "Трудозатраты по отделам")
    ax2.bar(dep["dep"], dep["h"], color=PALETTE[2])
    ax2.set_xticklabels(dep["dep"], rotation=60, ha="right", fontsize=7)
    ax2.set_ylabel("чел.-ч", fontsize=9)

    dep["per"] = (dep["h"] / dep["e"]).round(0)
    d2 = dep.sort_values("per", ascending=False)
    ax3 = style_ax(add_axes(fig, [0.61, 0.06, 0.36, 0.24]),
                   "Трудозатраты на одного сотрудника")
    ax3.bar(d2["dep"], d2["per"], color=BRAND)
    ax3.set_xticklabels(d2["dep"], rotation=60, ha="right", fontsize=7)
    ax3.set_ylabel("чел.-ч / чел.", fontsize=9)
    fig.savefig(os.path.join(ASSETS, "dashboard2.png"), facecolor="white")
    plt.close(fig)


# ДАШБОРД 3
def dash3():
    fig = make_canvas("3. Портфель проектов",
                      "Распределение проектов по типам и заказчикам, ведущие проекты",
                      active=3)
    ty = Q("""SELECT pr.project_type t, COUNT(DISTINCT pr.id) c, SUM(f.hours) h
              FROM fact_timesheet f JOIN dim_project pr ON pr.id=f.project_id
              GROUP BY pr.project_type""")
    ncust = Q("SELECT COUNT(DISTINCT customer) c FROM dim_project WHERE customer<>''")[
        "c"].iat[0]
    kpi_cards(fig, [(int(ty["c"].sum()), "Проектов всего"),
                    (int(ty.loc[ty.t == "Инвестиционный", "c"].sum()),
                     "Инвестиционных"),
                    (int(ncust), "Заказчиков")], y=0.80, h=0.085)

    ax1 = style_ax(
        add_axes(fig, [0.215, 0.40, 0.31, 0.27]), "Загрузка по типам проектов")
    ax1.bar(ty["t"], ty["h"], color=["#5A7FB5", "#E2231A"])
    for i, r in ty.iterrows():
        ax1.text(i, r["h"], f"{int(r['c'])} проектов",
                 ha="center", va="bottom", fontsize=8.5)
    ax1.set_ylabel("чел.-ч", fontsize=9)

    cu = Q("""SELECT pr.customer cu, SUM(f.hours) h FROM fact_timesheet f
              JOIN dim_project pr ON pr.id=f.project_id
              WHERE pr.customer<>'' GROUP BY pr.customer ORDER BY h DESC LIMIT 12""")
    ax2 = style_ax(
        add_axes(fig, [0.58, 0.40, 0.39, 0.27]), "Топ заказчиков по трудоёмкости")
    ax2.barh(cu["cu"][::-1], cu["h"][::-1], color=PALETTE[1])
    ax2.tick_params(axis="y", labelsize=7.5)
    ax2.set_xlabel("чел.-ч", fontsize=9)

    tp = Q("""SELECT pr.business_code bc, pr.name nm, pr.project_type t, SUM(f.hours) h
              FROM fact_timesheet f JOIN dim_project pr ON pr.id=f.project_id
              GROUP BY pr.business_code, pr.name, pr.project_type
              ORDER BY h DESC LIMIT 9""")
    ax3 = add_axes(fig, [0.185, 0.05, 0.79, 0.26])
    ax3.axis("off")
    ax3.set_title("Реестр ведущих проектов", color=DARK, fontsize=11.5,
                  fontweight="bold", loc="left")
    rows = [[r["bc"], (r["nm"][:54] + "…") if len(str(r["nm"])) > 55 else r["nm"],
             r["t"], spc(r["h"])] for _, r in tp.iterrows()]
    tab = ax3.table(cellText=rows,
                    colLabels=["Бизнес-код", "Наименование",
                               "Тип", "Трудозатраты, чел.-ч"],
                    colWidths=[0.16, 0.52, 0.16, 0.16], cellLoc="left", loc="upper left")
    tab.auto_set_font_size(False)
    tab.set_fontsize(8.2)
    tab.scale(1, 1.35)
    for (r, c), cell in tab.get_celld().items():
        cell.set_edgecolor("#E1E7F0")
        if r == 0:
            cell.set_facecolor(DARK)
            cell.set_text_props(color="white", fontweight="bold")
        elif r % 2 == 0:
            cell.set_facecolor("#F7F9FC")
    fig.savefig(os.path.join(ASSETS, "dashboard3.png"), facecolor="white")
    plt.close(fig)


# ДАШБОРД 4
def dash4():
    fig = make_canvas("4. Кадровые ресурсы",
                      "Численность персонала, движение кадров, структура по подразделениям",
                      active=4)
    hc = Q("""SELECT p.month_name m, p.date, SUM(h.headcount) hc, SUM(h.hired) hi,
              SUM(h.dismissed) di FROM fact_headcount h JOIN dim_period p ON p.id=h.period_id
              GROUP BY p.month_name, p.date ORDER BY p.date""")
    kpi_cards(fig, [(int(hc["hc"].mean()), "Среднеспис. численность"),
                    (int(hc["hi"].sum()), "Принято за период"),
                    (int(hc["di"].sum()), "Уволено за период")], y=0.80, h=0.085)

    ax1 = style_ax(add_axes(fig, [0.225, 0.12, 0.40, 0.50]),
                   "Динамика численности и движение кадров")
    x = np.arange(len(hc))
    ax1.bar(x, hc["hi"], color="#5A7FB5", label="Принято")
    ax1.bar(x, -hc["di"], color=BRAND, label="Уволено")
    ax1.set_xticks(x)
    ax1.set_xticklabels(hc["m"], rotation=25, ha="right")
    ax1.set_ylabel("чел. (движение)", fontsize=9)
    ax1b = ax1.twinx()
    ax1b.plot(x, hc["hc"], color=DARK, marker="o",
              linewidth=2.5, label="Численность")
    ax1b.set_ylabel("численность, чел.", fontsize=9, color=DARK)
    ax1b.grid(False)
    l1, la1 = ax1.get_legend_handles_labels()
    l2, la2 = ax1b.get_legend_handles_labels()
    ax1.legend(l1 + l2, la1 + la2, fontsize=8, frameon=False, loc="lower left")

    dep = Q("""SELECT d.code dep, COUNT(DISTINCT f.employee_id) e FROM fact_timesheet f
               JOIN dim_department d ON d.id=f.department_id
               GROUP BY d.code ORDER BY e DESC LIMIT 12""")
    ax2 = style_ax(
        add_axes(fig, [0.70, 0.10, 0.27, 0.55]), "Численность по отделам")
    ax2.barh(dep["dep"][::-1], dep["e"][::-1], color=PALETTE[2])
    ax2.set_xlabel("чел.", fontsize=9)
    ax2.tick_params(axis="y", labelsize=8)
    fig.savefig(os.path.join(ASSETS, "dashboard4.png"), facecolor="white")
    plt.close(fig)


# ДАШБОРД 5
def dash5():
    fig = make_canvas("5. Движение документации (S-кривая)",
                      "Плановый и фактический выпуск документации, накопительная S-кривая прогресса",
                      active=5)
    doc = Q("""SELECT p.month_name m, p.date, o.direction d, SUM(o.sheets) s, SUM(o.sets) st
               FROM fact_document_output o JOIN dim_period p ON p.id=o.period_id
               GROUP BY p.month_name, p.date, o.direction ORDER BY p.date""")
    tot_sheets = doc["s"].sum()
    tot_sets = doc["st"].sum()
    kpi_cards(fig, [(spc(tot_sheets), "Выпущено листов А1"),
                    (int(tot_sets), "Комплектов документации"),
                    (int(doc["d"].nunique()), "Направлений")], y=0.80, h=0.085)

    piv = doc.pivot_table(index="m", columns="d", values="s",
                          aggfunc="sum").reindex(MONTH_ORDER).fillna(0)
    ax1 = style_ax(
        add_axes(fig, [0.225, 0.12, 0.32, 0.50]), "Выпуск документации по месяцам")
    bottom = np.zeros(len(piv))
    for i, col in enumerate(piv.columns):
        ax1.bar(piv.index, piv[col], bottom=bottom,
                label=col, color=PALETTE[i % len(PALETTE)])
        bottom += piv[col].values
    ax1.set_xticklabels(piv.index, rotation=25, ha="right")
    ax1.set_ylabel("листов А1", fontsize=9)
    ax1.legend(fontsize=8, frameon=False)

    m = doc.groupby(["date", "m"], as_index=False)[
        "s"].sum().sort_values("date")
    m["fact"] = m["s"].cumsum()
    grand = m["fact"].iloc[-1]
    n = len(m)
    m["plan"] = [grand * (i + 1) / n for i in range(n)]
    ax2 = style_ax(
        add_axes(fig, [0.61, 0.10, 0.36, 0.55]), "S-кривая освоения документации")
    x = np.arange(n)
    ax2.plot(x, m["plan"], "--", color="#7A8B99",
             linewidth=2, label="План (накоп.)")
    ax2.plot(x, m["fact"], color=BRAND, marker="o",
             linewidth=2.8, label="Факт (накоп.)")
    ax2.fill_between(x, m["plan"], m["fact"], color=BRAND, alpha=0.08)
    ax2.set_xticks(x)
    ax2.set_xticklabels(m["m"], rotation=25, ha="right")
    ax2.set_ylabel("листов А1 (накопительно)", fontsize=9)
    ax2.legend(fontsize=8, frameon=False)
    fig.savefig(os.path.join(ASSETS, "dashboard5.png"), facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    dash1()
    print("dashboard1.png")
    dash2()
    print("dashboard2.png")
    dash3()
    print("dashboard3.png")
    dash4()
    print("dashboard4.png")
    dash5()
    print("dashboard5.png")
    print("Готово. Файлы в", ASSETS)
