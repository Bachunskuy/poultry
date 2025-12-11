import os
from typing import Optional
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.orm import declarative_base, Mapped, mapped_column
from sqlalchemy import String, Boolean, Integer, select
from models import UserInDB, UserCreate
from hashing import get_password_hash
# --- 1. Конфігурація Підключення ---

# Рядок підключення для MS SQL Server (використовуючи async, наприклад, через aioodbc)
# ПРИМІТКА: Вам потрібно налаштувати реальний ODBC драйвер на вашій машині або в Docker.
# Замініть P@ssw0rd123! на P%40ssw0rd123!
# Логін і пароль передаються як UID і PWD, що є найнадійнішим способом для ODBC.
# P@ssw0rd123! не потрібно кодувати, оскільки він у Query String.
SQL_CONN_STRING = os.environ.get(
    "SQL_CONN_STRING",
    "mssql+aioodbc://mssql/PoultryDB?odbc_connect=DRIVER%3D%7BODBC+Driver+17+for+SQL+Server%7D%3BSERVER%3Dmssql%3BDATABASE%3DPoultryDB%3BUID%3Dsa%3BPWD%3DP%40ssw0rd123%21%3BConnect+Timeout%3D60%3B"
)

engine = create_async_engine(
    SQL_CONN_STRING,
    echo=False  # Встановіть True, щоб бачити згенеровані SQL-запити
)

# Асинхронний менеджер сесій
AsyncSessionLocal = async_sessionmaker(
    engine,
    expire_on_commit=False,
    class_=AsyncSession
)

Base = declarative_base()


# --- 2. Декларативна Модель (Таблиця 'Users') ---

class UserTable(Base):
    __tablename__ = 'Users'

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    hashed_password: Mapped[str] = mapped_column(String(255))
    full_name: Mapped[str] = mapped_column(String(100))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    role: Mapped[str] = mapped_column(String(50), default="farmer")

    def to_user_in_db(self) -> UserInDB:
        """Конвертує модель БД у Pydantic модель."""
        return UserInDB(
            id=self.id,
            email=self.email,
            hashed_password=self.hashed_password,
            full_name=self.full_name,
            is_active=self.is_active,
            role=self.role
        )


# --- 3. Функції Ініціалізації БД ---

async def init_db():
    """Створює таблиці, якщо вони не існують."""
    async with engine.begin() as conn:
        # Для MSSQL, можливо, потрібно буде використовувати специфічні команди DDL
        # Але загальний підхід SQLAlchemy такий:
        await conn.run_sync(Base.metadata.create_all)
        print(" [DB:MSSQL] Database and tables ensured.")


# --- 4. Функції CRUD (DAO) ---

async def mssql_select_user_by_email(email: str) -> Optional[UserInDB]:
    """Виконує SELECT * FROM Users WHERE Email = :email."""
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(UserTable).where(UserTable.email == email)
        )
        db_user = result.scalars().first()
        if db_user:
            return db_user.to_user_in_db()
        return None


async def mssql_insert_new_user(user_data: UserCreate) -> UserInDB:
    """Виконує INSERT INTO Users і повертає створений об'єкт."""

    hashed_password = get_password_hash(user_data.password)

    new_user = UserTable(
        email=user_data.email,
        hashed_password=hashed_password,
        full_name=user_data.full_name,
        role="farmer",
        is_active=True
    )

    async with AsyncSessionLocal() as session:
        session.add(new_user)
        await session.commit()
        # Новий об'єкт містить згенерований ID після commit
        await session.refresh(new_user)

        return new_user.to_user_in_db()


# --- 5. Залежність FastAPI для Сесії ---

async def get_db_session() -> AsyncSession:
    """Залежність, що надає сесію БД для роутів (якщо потрібно)."""
    async with AsyncSessionLocal() as session:
        yield session