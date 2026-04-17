import os
from typing import Optional, List
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.orm import declarative_base, Mapped, mapped_column
from sqlalchemy import String, Integer, Float, DateTime, select, func, update
from datetime import datetime
from models import Resource, ResourceCreate, Transaction, ResourceType

SQL_CONN_STRING = os.environ.get(
    "SQL_CONN_STRING",
    "mssql+aioodbc://mssql/PoultryDB?odbc_connect=DRIVER%3D%7BODBC+Driver+17+for+SQL+Server%7D%3BSERVER%3Dmssql%3BDATABASE%3DPoultryDB%3BUID%3Dsa%3BPWD%3DP%40ssw0rd123%21%3BConnect+Timeout%3D60%3B"
)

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

    __tablename__ = 'Transactions'

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    resource_id: Mapped[int] = mapped_column(Integer)
    quantity_change: Mapped[float] = mapped_column(Float)
    transaction_type: Mapped[str] = mapped_column(String(50))
    batch_id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime, default=func.now())

    def to_pydantic(self) -> Transaction:
        return Transaction(**self.__dict__)

async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        print(" [DB:MSSQL] Resource Database and tables ensured (Resources, Transactions).")

async def mssql_insert_resource(resource_data: ResourceCreate) -> Resource:
    new_resource = ResourceTable(**resource_data.model_dump())
    async with AsyncSessionLocal() as session:
        session.add(new_resource)
        await session.commit()
        await session.refresh(new_resource)
        return new_resource.to_pydantic()


async def mssql_select_all_resources() -> List[Resource]:
    async with AsyncSessionLocal() as session:
        result = await session.execute(select(ResourceTable))
        return [res.to_pydantic() for res in result.scalars().all()]


async def mssql_select_resource_by_id(resource_id: int) -> Optional[Resource]:
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(ResourceTable).where(ResourceTable.id == resource_id)
        )
        db_resource = result.scalars().first()
        if db_resource:
            return db_resource.to_pydantic()
        return None

async def mssql_process_transaction(transaction_data: Transaction) -> Transaction:

    async with AsyncSessionLocal() as session:

        resource_result = await session.execute(
            select(ResourceTable).where(ResourceTable.id == transaction_data.resource_id)
        )
        db_resource = resource_result.scalars().first()

        if not db_resource:
            raise ValueError(f"Resource with ID {transaction_data.resource_id} not found in MSSQL.")

        change = transaction_data.quantity_change
        if transaction_data.transaction_type == "outbound":
            change = -abs(change)
        elif transaction_data.transaction_type == "inbound":
            change = abs(change)

        new_stock = db_resource.current_stock + change

        if new_stock < 0:
            await session.rollback()
            raise ValueError("Insufficient stock for this transaction.")

        db_resource.current_stock = new_stock

        new_transaction = TransactionTable(
            resource_id=transaction_data.resource_id,
            quantity_change=change,
            transaction_type=transaction_data.transaction_type,
            batch_id=transaction_data.batch_id,
        )
        session.add(new_transaction)

        await session.commit()
        await session.refresh(new_transaction)

        return new_transaction.to_pydantic()


async def mssql_select_all_transactions() -> List[Transaction]:
    async with AsyncSessionLocal() as session:
        result = await session.execute(select(TransactionTable).order_by(TransactionTable.timestamp.desc()))
        return [tx.to_pydantic() for tx in result.scalars().all()]