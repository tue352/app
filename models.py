"""
Модель данных подсистемы отчётности (схема «звезда»).

Реализована на SQLAlchemy ORM. Для локальной разработки используется SQLite,
для промышленной эксплуатации — PostgreSQL: меняется только строка подключения
DATABASE_URL, определения таблиц остаются неизменными.
"""
import os
from sqlalchemy import (
    create_engine, Column, Integer, BigInteger, String, Date, DateTime,
    Numeric, Boolean, ForeignKey, Index, func
)
from sqlalchemy.orm import declarative_base, relationship, sessionmaker

# Подключение к БД
# По умолчанию подсистема работает с СУБД PostgreSQL (промышленная эксплуатация).
# Параметры подключения задаются переменными окружения; при их отсутствии
# используются значения по умолчанию для локальной установки PostgreSQL.
# Можно задать строку подключения целиком одной переменной DATABASE_URL, напр.:
#   postgresql+psycopg2://reporting:reporting@localhost:5432/reporting
# Либо отдельными переменными PG_HOST, PG_PORT, PG_DB, PG_USER, PG_PASSWORD.
#
# Для быстрой проверки без установки PostgreSQL можно переключиться на SQLite,
# задав переменную окружения USE_SQLITE=1.
# путь к бд
if os.getenv("USE_SQLITE") == "1":
    DATABASE_URL = "sqlite:///" + \
        os.path.join(os.path.dirname(__file__), "reporting.db")
else:
    DATABASE_URL = os.getenv("DATABASE_URL") or (
        "postgresql+psycopg2://"
        f"{os.getenv('PG_USER', 'reporting')}:"
        f"{os.getenv('PG_PASSWORD', 'reporting')}@"
        f"{os.getenv('PG_HOST', 'localhost')}:"
        f"{os.getenv('PG_PORT', '5432')}/"
        f"{os.getenv('PG_DB', 'reporting')}"
    )

engine = create_engine(DATABASE_URL, future=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, future=True)
Base = declarative_base()


# ============================ ИЗМЕРЕНИЯ (DIM) ================================
class DimPeriod(Base):
    """Календарное измерение (день / месяц / квартал / год)."""
    __tablename__ = "dim_period"
    id = Column(Integer, primary_key=True)
    date = Column(Date, nullable=False, unique=True)
    year = Column(Integer, nullable=False)
    quarter = Column(Integer, nullable=False)
    month = Column(Integer, nullable=False)
    month_name = Column(String(20), nullable=False)


class DimDepartment(Base):
    """Подразделение инжинирингового центра (отдел)."""
    __tablename__ = "dim_department"
    id = Column(Integer, primary_key=True)
    code = Column(String(30), nullable=False, unique=True)   # напр. ИЦС.АСО
    name = Column(String(120))
    block = Column(String(30))                                # напр. ИЦС / УК


class DimProject(Base):
    """Проект (операционный/инвестиционный) со справочными атрибутами."""
    __tablename__ = "dim_project"
    id = Column(Integer, primary_key=True)
    business_code = Column(String(50), unique=True)
    name = Column(String(400))
    # дивизион (Сибирь, Урал, Ванадий и т.д.)
    division = Column(String(60))
    company = Column(String(120))      # юр. лицо-заказчик
    direction = Column(String(60))     # направление: ОД / ИД / Сметы
    project_type = Column(String(40))  # тип: операционный / инвестиционный
    customer = Column(String(160))     # заказчик (цех/предприятие)
    pm = Column(String(160))           # руководитель проекта


class DimEmployee(Base):
    """Сотрудник."""
    __tablename__ = "dim_employee"
    id = Column(Integer, primary_key=True)
    tab_number = Column(String(20), unique=True)
    full_name = Column(String(160))
    department_id = Column(Integer, ForeignKey("dim_department.id"))
    is_project_staff = Column(Boolean, default=True)
    department = relationship("DimDepartment")


class DimKPI(Base):
    """Справочник показателей с методикой расчёта и целевым значением."""
    __tablename__ = "dim_kpi"
    id = Column(Integer, primary_key=True)
    code = Column(String(40), unique=True)
    name = Column(String(200))
    unit = Column(String(40))
    formula = Column(String(400))
    target = Column(Numeric(14, 2))


# ============================ ФАКТЫ (FACT) ==================================
class FactTimesheet(Base):
    """Факт трудозатрат: часы сотрудника по проекту за период."""
    __tablename__ = "fact_timesheet"
    id = Column(BigInteger().with_variant(Integer, "sqlite"),
                primary_key=True, autoincrement=True)  # BIGINT в PostgreSQL
    period_id = Column(Integer, ForeignKey("dim_period.id"), nullable=False)
    employee_id = Column(Integer, ForeignKey(
        "dim_employee.id"), nullable=False)
    department_id = Column(Integer, ForeignKey(
        "dim_department.id"), nullable=False)
    project_id = Column(Integer, ForeignKey("dim_project.id"))
    work_date = Column(Date, nullable=False)
    hours = Column(Numeric(8, 2), nullable=False, default=0)
    direction = Column(String(60))     # ОД / ИД / Сметы / непроектная
    cost_type = Column(String(120))    # тип затрат
    created_at = Column(DateTime, server_default=func.now())


class FactBudget(Base):
    """Факт бюджета затрат по статьям за период (демонстрационная таблица)."""
    __tablename__ = "fact_budget"
    id = Column(Integer, primary_key=True)
    period_id = Column(Integer, ForeignKey("dim_period.id"), nullable=False)
    department_id = Column(Integer, ForeignKey("dim_department.id"))
    item = Column(String(80))          # статья: ФОТ / ИТ / АХО / Аренда
    plan_amount = Column(Numeric(16, 2))
    fact_amount = Column(Numeric(16, 2))


class FactHeadcount(Base):
    """Факт численности персонала по подразделению за период."""
    __tablename__ = "fact_headcount"
    id = Column(Integer, primary_key=True)
    period_id = Column(Integer, ForeignKey("dim_period.id"), nullable=False)
    department_id = Column(Integer, ForeignKey("dim_department.id"))
    headcount = Column(Integer)
    hired = Column(Integer, default=0)
    dismissed = Column(Integer, default=0)


class FactDocumentOutput(Base):
    """Факт выпуска документации (комплекты/листы) по проекту за период."""
    __tablename__ = "fact_document_output"
    id = Column(Integer, primary_key=True)
    period_id = Column(Integer, ForeignKey("dim_period.id"), nullable=False)
    project_id = Column(Integer, ForeignKey("dim_project.id"))
    direction = Column(String(60))
    sheets = Column(Numeric(12, 2))    # объём в листах А1
    sets = Column(Integer)             # количество комплектов


# ============================ БЕЗОПАСНОСТЬ ==================================
class AppUser(Base):
    """Учётная запись пользователя подсистемы."""
    __tablename__ = "app_user"
    id = Column(Integer, primary_key=True)
    login = Column(String(60), unique=True, nullable=False)
    full_name = Column(String(160))
    # admin/manager/head/director/viewer
    role = Column(String(40), nullable=False)
    department_code = Column(String(30))       # ограничение области видимости
    password_hash = Column(String(128))


class LoadLog(Base):
    """Журнал загрузки данных ETL-процессом."""
    __tablename__ = "load_log"
    id = Column(Integer, primary_key=True)
    source = Column(String(120))
    rows = Column(Integer)
    status = Column(String(20))
    started_at = Column(DateTime, server_default=func.now())
    message = Column(String(400))


class AuditLog(Base):
    """Журнал действий пользователей."""
    __tablename__ = "audit_log"
    id = Column(Integer, primary_key=True)
    login = Column(String(60))
    action = Column(String(120))
    ts = Column(DateTime, server_default=func.now())


# Индексы по часто используемым в запросах полям
Index("ix_ts_period", FactTimesheet.period_id)
Index("ix_ts_project", FactTimesheet.project_id)
Index("ix_ts_dept", FactTimesheet.department_id)
Index("ix_ts_workdate", FactTimesheet.work_date)


def init_db():
    """Создать все таблицы (идемпотентно)."""
    Base.metadata.create_all(engine)


if __name__ == "__main__":
    init_db()
    print("Схема БД создана:", DATABASE_URL)
