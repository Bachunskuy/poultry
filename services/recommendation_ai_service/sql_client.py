import os
from typing import Optional, List
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.orm import declarative_base, Mapped, mapped_column
from sqlalchemy import String, Integer, DateTime, select, func
from datetime import datetime
from sqlalchemy.types import NVARCHAR
from models import Recommendation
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

class RecommendationTable(Base):
    __tablename__ = 'Recommendations'

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    log_id: Mapped[int] = mapped_column(Integer, unique=True, index=True)  # ID з Livestock Service
    batch_id: Mapped[int] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(NVARCHAR(50))  # <--- ЗМІНА ТУТ
    message: Mapped[str] = mapped_column(NVARCHAR(500))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())

    def to_pydantic(self) -> Recommendation:
        return Recommendation(
            id=self.id,
            log_id=self.log_id,
            batch_id=self.batch_id,
            status=self.status,
            message=self.message,
            created_at=self.created_at
        )

async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        print(" [DB:MSSQL] AI Service Database and tables ensured (Recommendations).")

async def mssql_insert_recommendation(recommendation_data: Recommendation) -> Recommendation:
    new_rec = RecommendationTable(
        log_id=recommendation_data.log_id,
        batch_id=recommendation_data.batch_id,
        status=recommendation_data.status,
        message=recommendation_data.message,
    )

    async with AsyncSessionLocal() as session:
        async with session.begin():
            session.add(new_rec)

        await session.refresh(new_rec)
        return new_rec.to_pydantic()


async def mssql_select_all_recommendations() -> List[Recommendation]:
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(RecommendationTable).order_by(RecommendationTable.created_at.desc())
        )
        return [rec.to_pydantic() for rec in result.scalars().all()]


async def mssql_select_recommendation_by_log_id(log_id: int) -> Optional[Recommendation]:
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(RecommendationTable).where(RecommendationTable.log_id == log_id)
        )
        db_rec = result.scalars().first()
        if db_rec:
            return db_rec.to_pydantic()
        return None