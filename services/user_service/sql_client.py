import os
from typing import Optional
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.orm import declarative_base, Mapped, mapped_column
from sqlalchemy import String, Integer, select
# Імпортуємо NVARCHAR спеціально для MS SQL
from sqlalchemy.dialects.mssql import NVARCHAR

SQL_CONN_STRING = os.environ.get(
    "SQL_CONN_STRING",
    "mssql+aioodbc://sa:P%40ssw0rd123%21@mssql:1433/PoultryDB?driver=ODBC+Driver+17+for+SQL+Server"
)

engine = create_async_engine(SQL_CONN_STRING, echo=False)
AsyncSessionLocal = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)
Base = declarative_base()

class UserTable(Base):
    __tablename__ = 'Users'

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    # Використовуємо NVARCHAR замість String для підтримки української мови
    company_name: Mapped[str] = mapped_column(NVARCHAR(255))
    first_name: Mapped[str] = mapped_column(NVARCHAR(100))
    last_name: Mapped[str] = mapped_column(NVARCHAR(100))
    phone: Mapped[str] = mapped_column(NVARCHAR(20))
    email: Mapped[str] = mapped_column(NVARCHAR(255), unique=True, index=True)
    username: Mapped[str] = mapped_column(NVARCHAR(100), unique=True, index=True)
    hashed_password: Mapped[str] = mapped_column(NVARCHAR(255))
    role: Mapped[str] = mapped_column(NVARCHAR(50), default="manager")

async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

async def get_user_by_username(username: str) -> Optional[UserTable]:
    async with AsyncSessionLocal() as session:
        result = await session.execute(select(UserTable).where(UserTable.username == username))
        return result.scalar_one_or_none()

async def get_user_by_email(email: str) -> Optional[UserTable]:
    async with AsyncSessionLocal() as session:
        result = await session.execute(select(UserTable).where(UserTable.email == email))
        return result.scalar_one_or_none()