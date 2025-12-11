import os
from typing import Optional, List
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.orm import declarative_base, Mapped, mapped_column
from sqlalchemy import String, Integer, DateTime, select, func
from datetime import datetime
from sqlalchemy.types import NVARCHAR
# Локальний імпорт моделей
from models import Recommendation
from sqlalchemy.pool import NullPool
# --- 1. Конфігурація Підключення ---

# Замініть P@ssw0rd123! на P%40ssw0rd123! (URL-кодування для @)
# Логін і пароль передаються як UID і PWD, що є найнадійнішим способом для ODBC.
# P@ssw0rd123! не потрібно кодувати, оскільки він у Query String.
SQL_CONN_STRING = os.environ.get(
    "SQL_CONN_STRING",
    "mssql+aioodbc://mssql/PoultryDB?odbc_connect=DRIVER%3D%7BODBC+Driver+17+for+SQL+Server%7D%3BSERVER%3Dmssql%3BDATABASE%3DPoultryDB%3BUID%3Dsa%3BPWD%3DP%40ssw0rd123%21%3BConnect+Timeout%3D60%3B"
)
engine = create_async_engine(
    SQL_CONN_STRING,
    echo=False,
    # !!! ВИПРАВЛЕНО: ВИМКНЕННЯ ПУЛУ З'ЄДНАНЬ ДЛЯ УНИКНЕННЯ АСИНХРОННИХ КОНФЛІКТІВ !!!
    poolclass=NullPool  # <--- КРИТИЧНО ВАЖЛИВО ДЛЯ AIOODBC/ASYNCIO КОНФЛІКТІВ
)

AsyncSessionLocal = async_sessionmaker(
    engine,
    expire_on_commit=False,
    autocommit=False,  # <--- ДОДАНО
    autoflush=False,  # <--- ДОДАНО
    class_=AsyncSession
)

Base = declarative_base()


# --- 2. Декларативна Модель (Таблиця 'Recommendations') ---

class RecommendationTable(Base):
    """Таблиця для Рекомендацій, згенерованих AI"""
    __tablename__ = 'Recommendations'

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    log_id: Mapped[int] = mapped_column(Integer, unique=True, index=True)  # ID з Livestock Service
    batch_id: Mapped[int] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(NVARCHAR(50))  # <--- ЗМІНА ТУТ
    message: Mapped[str] = mapped_column(NVARCHAR(500))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())

    def to_pydantic(self) -> Recommendation:
        """Конвертує модель БД у Pydantic модель Recommendation."""
        return Recommendation(
            id=self.id,
            log_id=self.log_id,
            batch_id=self.batch_id,
            status=self.status,
            message=self.message,
            created_at=self.created_at
        )


# --- 3. Функції Ініціалізації БД ---

async def init_db():
    """Створює таблиці в MS SQL Server, якщо вони не існують."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        print(" [DB:MSSQL] AI Service Database and tables ensured (Recommendations).")


# --- 4. Функції CRUD (Recommendations) ---

async def mssql_insert_recommendation(recommendation_data: Recommendation) -> Recommendation:
    """Виконує реальний INSERT до Recommendations."""

    new_rec = RecommendationTable(
        log_id=recommendation_data.log_id,
        batch_id=recommendation_data.batch_id,
        status=recommendation_data.status,
        message=recommendation_data.message,
    )

    async with AsyncSessionLocal() as session:
        # !!! ВИКОРИСТОВУЄМО АТОМАРНИЙ БЛОК ДЛЯ ГАРАНТІЇ УСПІХУ/ВІДКОТУ !!!
        async with session.begin():
            session.add(new_rec)

        # await session.commit() - більше не потрібен тут

        await session.refresh(new_rec)
        return new_rec.to_pydantic()


async def mssql_select_all_recommendations() -> List[Recommendation]:
    """Виконує реальний SELECT * від Recommendations."""
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(RecommendationTable).order_by(RecommendationTable.created_at.desc())
        )
        return [rec.to_pydantic() for rec in result.scalars().all()]


async def mssql_select_recommendation_by_log_id(log_id: int) -> Optional[Recommendation]:
    """Виконує реальний SELECT від Recommendations за log_id."""
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(RecommendationTable).where(RecommendationTable.log_id == log_id)
        )
        db_rec = result.scalars().first()
        if db_rec:
            return db_rec.to_pydantic()
        return None