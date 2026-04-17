from fastapi import FastAPI, status, Depends, HTTPException
import uvicorn
from models import Resource, ResourceCreate, Transaction
from sql_client import (
    mssql_insert_resource,
    mssql_select_all_resources,
    mssql_select_resource_by_id,
    mssql_process_transaction,
    mssql_select_all_transactions,
    init_db
)

from models import UserInDB #
from security import get_current_user
app = FastAPI(title="Resource Service - Inventory & Expenses (MS SQL)")

@app.on_event("startup")
async def startup_event():
    print(" [i] Initializing MS SQL Resource Database...")
    await init_db()

@app.post("/api/v1/resources/", response_model=Resource, status_code=status.HTTP_201_CREATED)
async def create_resource(
    resource_data: ResourceCreate,
    current_user: UserInDB = Depends(get_current_user)
):
    return await mssql_insert_resource(resource_data)

@app.get("/api/v1/resources/", response_model=list[Resource])
async def list_resources(current_user: UserInDB = Depends(get_current_user)):
    return await mssql_select_all_resources() # <-- Асинхронний виклик

@app.get("/api/v1/resources/{resource_id}", response_model=Resource)
async def get_resource(resource_id: int, current_user: UserInDB = Depends(get_current_user)):
    resource = await mssql_select_resource_by_id(resource_id) # <-- Асинхронний виклик
    if not resource:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resource not found")
    return resource

@app.post("/api/v1/transactions/", response_model=Transaction, status_code=status.HTTP_201_CREATED)
async def create_transaction(
    transaction_data: Transaction,
    current_user: UserInDB = Depends(get_current_user)
):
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