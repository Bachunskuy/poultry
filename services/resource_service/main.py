from fastapi import FastAPI, status, Depends, HTTPException
import uvicorn
# Виправляємо імпорти на локальні
from models import Resource, ResourceCreate, Transaction
from sql_client import ( # <-- НОВИЙ ІМПОРТ MS SQL
    mssql_insert_resource,
    mssql_select_all_resources,
    mssql_select_resource_by_id,
    mssql_process_transaction,
    mssql_select_all_transactions,
    init_db
)
# Припускаємо, що User Service security доступний для імпорту:
from models import UserInDB #
from security import get_current_user
app = FastAPI(title="Resource Service - Inventory & Expenses (MS SQL)")

# --- Ініціалізація БД при запуску ---
@app.on_event("startup")
async def startup_event():
    print(" [i] Initializing MS SQL Resource Database...")
    await init_db()

# --- 1. Роути для Ресурсів (CRUD) ---

@app.post("/api/v1/resources/", response_model=Resource, status_code=status.HTTP_201_CREATED)
async def create_resource(
    resource_data: ResourceCreate,
    current_user: UserInDB = Depends(get_current_user)
):
    """Створення нового типу ресурсу (РЕАЛЬНИЙ MS SQL INSERT)."""
    return await mssql_insert_resource(resource_data) # <-- Асинхронний виклик

@app.get("/api/v1/resources/", response_model=list[Resource])
async def list_resources(current_user: UserInDB = Depends(get_current_user)):
    """Отримання списку всіх ресурсів та їх поточних запасів (РЕАЛЬНИЙ MS SQL SELECT)."""
    return await mssql_select_all_resources() # <-- Асинхронний виклик

@app.get("/api/v1/resources/{resource_id}", response_model=Resource)
async def get_resource(resource_id: int, current_user: UserInDB = Depends(get_current_user)):
    """Отримання деталей конкретного ресурсу (РЕАЛЬНИЙ MS SQL SELECT)."""
    resource = await mssql_select_resource_by_id(resource_id) # <-- Асинхронний виклик
    if not resource:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resource not found")
    return resource

# --- 2. Роут для Транзакцій (Витрати/Поповнення) ---

@app.post("/api/v1/transactions/", response_model=Transaction, status_code=status.HTTP_201_CREATED)
async def create_transaction(
    transaction_data: Transaction,
    current_user: UserInDB = Depends(get_current_user)
):
    """Створення транзакції, яка оновлює запас ресурсу (РЕАЛЬНА АТОМАРНА MS SQL ТРАНЗАКЦІЯ)."""
    try:
        new_transaction = await mssql_process_transaction(transaction_data) # <-- Асинхронний виклик
        return new_transaction
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

@app.get("/api/v1/transactions/", response_model=list[Transaction])
async def list_transactions(current_user: UserInDB = Depends(get_current_user)):
    """Отримання історії всіх транзакцій (РЕАЛЬНИЙ MS SQL SELECT)."""
    return await mssql_select_all_transactions() # <-- Асинхронний виклик

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8003)