import os
from typing import Optional, List
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.orm import declarative_base, Mapped, mapped_column
from sqlalchemy import String, Integer, Float, DateTime, select, ForeignKey, func
from datetime import datetime
# Локальний імпорт моделей
from models import DailyLogCreate, DailyLog, DailyLogEvent
from sqlalchemy.pool import NullPool

# --- 1. Конфігурація Підключення ---

# Рядок підключення для MS SQL Server (потрібен налаштований ODBC Driver 17)
# Замініть P@ssw0rd123! на P%40ssw0rd123! (URL-кодування для @)
# Логін і пароль передаються як UID і PWD, що є найнадійнішим способом для ODBC.
# P@ssw0rd123! не потрібно кодувати, оскільки він у Query String.
SQL_CONN_STRING = os.environ.get(
    "SQL_CONN_STRING",
    "mssql+aioodbc://mssql/PoultryDB?odbc_connect=DRIVER%3D%7BODBC+Driver+17+for+SQL+Server%7D%3BSERVER%3Dmssql%3BDATABASE%3DPoultryDB%3BUID%3Dsa%3BPWD%3DP%40ssw0rd123%21%3BConnect+Timeout%3D60%3B"
)
# Зверніть увагу: ми видаляємо :1433, оскільки MSSQL є хостом і порт за замовчуванням

engine = create_async_engine(
    SQL_CONN_STRING,
    echo=False,
    # !!! ВИПРАВЛЕНО: ВИМКНЕННЯ ПУЛУ З'ЄДНАНЬ ДЛЯ УНИКНЕННЯ АСИНХРОННИХ КОНФЛІКТІВ !!!
    poolclass=NullPool  # <--- КРИТИЧНО ВАЖЛИВО ДЛЯ AIOODBC/ASYNCIO КОНФЛІКТІВ
)

AsyncSessionLocal = async_sessionmaker(
    engine,
    expire_on_commit=False,
    autocommit=False,  # <--- ПОВИННО БУТИ ЯВНО ВСТАНОВЛЕНО
    autoflush=False,   # <--- ПОВИННО БУТИ ЯВНО ВСТАНОВЛЕНО
    class_=AsyncSession
)

Base = declarative_base()


# --- 2. Декларативні Моделі (Таблиці) ---
# Ми тут спрощуємо, не додаючи BatchTable, якщо її немає у ваших моделях,
# але в реальності вона потрібна через ForeignKey.
# Якщо моделі Batch немає у .models, цей код викличе помилку.

class DailyLogTable(Base):
    """Таблиця для Щоденного Обліку (Daily Log)"""
    __tablename__ = 'DailyLogs'

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    # Припускаємо, що таблиця Batches існує і batch_id має Foreign Key
    batch_id: Mapped[int] = mapped_column(Integer)  # ForeignKey('Batches.id')
    log_date: Mapped[datetime] = mapped_column(DateTime, default=func.now())

    # Метрики
    temperature_celsius: Mapped[float] = mapped_column(Float)
    humidity_percent: Mapped[float] = mapped_column(Float)
    water_consumption_liters: Mapped[float] = mapped_column(Float)
    feed_consumption_kg: Mapped[float] = mapped_column(Float)
    mortality_count: Mapped[int] = mapped_column(Integer)
    avg_weight_g: Mapped[float] = mapped_column(Float)

    def to_pydantic(self) -> DailyLog:
        """Конвертує модель БД у Pydantic модель DailyLog."""
        return DailyLog(
            id=self.id,
            batch_id=self.batch_id,
            log_date=self.log_date.date(),  # Конвертуємо datetime назад у date для Pydantic
            temperature_celsius=self.temperature_celsius,
            humidity_percent=self.humidity_percent,
            water_consumption_liters=self.water_consumption_liters,
            feed_consumption_kg=self.feed_consumption_kg,
            mortality_count=self.mortality_count,
            avg_weight_g=self.avg_weight_g
        )


# --- 3. Функції Ініціалізації БД ---

async def init_db():
    """Створює таблиці в MS SQL Server, якщо вони не існують."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        print(" [DB:MSSQL] Livestock Database and tables ensured (DailyLogs).")


# --- 4. Функції CRUD (Daily Logs) ---

async def mssql_insert_daily_log(log_data: DailyLogCreate) -> DailyLog:
    """Виконує реальний INSERT до DailyLogs."""
    data = log_data.model_dump(exclude={"log_date"})

    # Створюємо об'єкт БД, конвертуючи Pydantic у модель SQLAlchemy
    new_log = DailyLogTable(
        **data,  # <--- Розпаковуємо всі інші поля
        log_date=datetime.combine(log_data.log_date, datetime.min.time())
    )

    async with AsyncSessionLocal() as session:
        async with session.begin():
            session.add(new_log)
        await session.refresh(new_log)
        return new_log.to_pydantic()


async def mssql_select_daily_log(log_id: int) -> Optional[DailyLog]:
    """Виконує реальний SELECT від DailyLogs за ID."""
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(DailyLogTable).where(DailyLogTable.id == log_id)
        )
        db_log = result.scalars().first()
        if db_log:
            return db_log.to_pydantic()
        return None