import os
from typing import Optional, List
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.orm import declarative_base, Mapped, mapped_column
from sqlalchemy import String, Integer, Float, DateTime, select, ForeignKey, func
from datetime import datetime
from models import DailyLogCreate, DailyLog, DailyLogEvent
from sqlalchemy.pool import NullPool

SQL_CONN_STRING = os.environ.get(
    "SQL_CONN_STRING",
    "mssql+aioodbc://mssql/PoultryDB?odbc_connect=DRIVER%3D%7BODBC+Driver+17+for+SQL+Server%7D%3BSERVER%3Dmssql%3BDATABASE%3DPoultryDB%3BUID%3Dsa%3BPWD%3DP%40ssw0rd123%21%3BConnect+Timeout%3D60%3B"
)

engine = create_async_engine(
    SQL_CONN_STRING,
    echo=False,
    poolclass=NullPool
)

AsyncSessionLocal = async_sessionmaker(
    engine,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False,
    class_=AsyncSession
)

Base = declarative_base()

class DailyLogTable(Base):
    __tablename__ = 'DailyLogs'

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    batch_id: Mapped[int] = mapped_column(Integer)  # ForeignKey('Batches.id')
    log_date: Mapped[datetime] = mapped_column(DateTime, default=func.now())

    temperature_celsius: Mapped[float] = mapped_column(Float)
    humidity_percent: Mapped[float] = mapped_column(Float)
    water_consumption_liters: Mapped[float] = mapped_column(Float)
    feed_consumption_kg: Mapped[float] = mapped_column(Float)
    mortality_count: Mapped[int] = mapped_column(Integer)
    avg_weight_g: Mapped[float] = mapped_column(Float)

    def to_pydantic(self) -> DailyLog:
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

async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        print(" [DB:MSSQL] Livestock Database and tables ensured (DailyLogs).")

async def mssql_insert_daily_log(log_data: DailyLogCreate) -> DailyLog:
    data = log_data.model_dump(exclude={"log_date"})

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
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(DailyLogTable).where(DailyLogTable.id == log_id)
        )
        db_log = result.scalars().first()
        if db_log:
            return db_log.to_pydantic()
        return None