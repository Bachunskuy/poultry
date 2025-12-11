import os
from typing import Optional, List
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.orm import declarative_base, Mapped, mapped_column
from sqlalchemy import String, Integer, Float, DateTime, select, func, update
from datetime import datetime
from models import Resource, ResourceCreate, Transaction, ResourceType

# --- 1. Конфігурація Підключення ---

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
    echo=False
)

AsyncSessionLocal = async_sessionmaker(
    engine,
    expire_on_commit=False,
    class_=AsyncSession
)

Base = declarative_base()


# --- 2. Декларативні Моделі (Таблиці) ---

class ResourceTable(Base):
    """Таблиця для Ресурсів (Запасів)"""
    __tablename__ = 'Resources'

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(100), unique=True)
    resource_type: Mapped[str] = mapped_column(String(50))
    unit: Mapped[str] = mapped_column(String(50))
    current_stock: Mapped[float] = mapped_column(Float, default=0.0)

    def to_pydantic(self) -> Resource:
        return Resource(**self.__dict__)


class TransactionTable(Base):
    """Таблиця для Обліку Транзакцій (Витрати/Поповнення)"""
    __tablename__ = 'Transactions'

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    resource_id: Mapped[int] = mapped_column(Integer)
    quantity_change: Mapped[float] = mapped_column(Float)
    transaction_type: Mapped[str] = mapped_column(String(50))
    batch_id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime, default=func.now())

    def to_pydantic(self) -> Transaction:
        return Transaction(**self.__dict__)


# --- 3. Функції Ініціалізації БД ---

async def init_db():
    """Створює таблиці в MS SQL Server."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        print(" [DB:MSSQL] Resource Database and tables ensured (Resources, Transactions).")


# --- 4. Функції CRUD (Resources) ---

async def mssql_insert_resource(resource_data: ResourceCreate) -> Resource:
    """Виконує INSERT до Resources."""
    new_resource = ResourceTable(**resource_data.model_dump())
    async with AsyncSessionLocal() as session:
        session.add(new_resource)
        await session.commit()
        await session.refresh(new_resource)
        return new_resource.to_pydantic()


async def mssql_select_all_resources() -> List[Resource]:
    """Виконує SELECT * від Resources."""
    async with AsyncSessionLocal() as session:
        result = await session.execute(select(ResourceTable))
        return [res.to_pydantic() for res in result.scalars().all()]


async def mssql_select_resource_by_id(resource_id: int) -> Optional[Resource]:
    """Виконує SELECT від Resources за ID."""
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(ResourceTable).where(ResourceTable.id == resource_id)
        )
        db_resource = result.scalars().first()
        if db_resource:
            return db_resource.to_pydantic()
        return None


# --- 5. Транзакційна Логіка ---

async def mssql_process_transaction(transaction_data: Transaction) -> Transaction:
    """
    Виконує асинхронну транзакцію MS SQL: UPDATE Resources та INSERT Transactions.
    """
    async with AsyncSessionLocal() as session:
        # Починаємо транзакцію автоматично з async with session

        # 1. SELECT FOR UPDATE (Концептуально, у SQLAlchemy це неявне)
        resource_result = await session.execute(
            select(ResourceTable).where(ResourceTable.id == transaction_data.resource_id)
        )
        db_resource = resource_result.scalars().first()

        if not db_resource:
            raise ValueError(f"Resource with ID {transaction_data.resource_id} not found in MSSQL.")

        # 2. Розрахунок зміни
        change = transaction_data.quantity_change
        if transaction_data.transaction_type == "outbound":
            change = -abs(change)
        elif transaction_data.transaction_type == "inbound":
            change = abs(change)

        new_stock = db_resource.current_stock + change

        if new_stock < 0:
            # Не дозволяємо від'ємний баланс
            await session.rollback()
            raise ValueError("Insufficient stock for this transaction.")

        # 3. UPDATE Resources
        db_resource.current_stock = new_stock

        # 4. INSERT Transactions
        new_transaction = TransactionTable(
            resource_id=transaction_data.resource_id,
            quantity_change=change,  # Зберігаємо фактичну зміну (+/-)
            transaction_type=transaction_data.transaction_type,
            batch_id=transaction_data.batch_id,
        )
        session.add(new_transaction)

        # 5. COMMIT (обидві операції виконуються атомарно)
        await session.commit()
        await session.refresh(new_transaction)

        return new_transaction.to_pydantic()


async def mssql_select_all_transactions() -> List[Transaction]:
    """Виконує SELECT * від Transactions."""
    async with AsyncSessionLocal() as session:
        result = await session.execute(select(TransactionTable).order_by(TransactionTable.timestamp.desc()))
        return [tx.to_pydantic() for tx in result.scalars().all()]