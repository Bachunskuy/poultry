from fastapi import FastAPI, status, HTTPException, Depends
import threading
import uvicorn
# Виправляємо імпорт на локальний
from consumer import start_consumer
from models import Recommendation
from sql_client import (  # <-- НОВИЙ ІМПОРТ MS SQL
    mssql_select_all_recommendations,
    mssql_select_recommendation_by_log_id,
    init_db
)
# Виправляємо відносний імпорт, якщо це монорепозиторій
from models import UserInDB #
from security import get_current_user

import asyncio
app = FastAPI(title="Recommendation AI Service (MS SQL)")

@app.on_event("startup")
async def startup_event():
    print(" [i] Initializing MS SQL Recommendation Database...")
    await init_db()

    # !!! ВИДАЛИТИ ВСІ РЯДКИ З GLOBAL_LOOP З ЦІЄЇ ФУНКЦІЇ !!!
    # global GLOBAL_LOOP
    # GLOBAL_LOOP = asyncio.get_event_loop()

    # Запускаємо консюмер у окремому потоці
    threading.Thread(target=start_consumer, daemon=True).start()


# --- API Роути для Перегляду Рекомендацій ---

@app.get("/api/v1/recommendations/", response_model=list[Recommendation])
async def list_recommendations(current_user: UserInDB = Depends(get_current_user)):
    """Отримати всі згенеровані рекомендації (РЕАЛЬНИЙ MS SQL SELECT)."""
    return await mssql_select_all_recommendations()


@app.get("/api/v1/recommendations/log/{log_id}", response_model=Recommendation)
async def get_recommendation_by_log_id(log_id: int, current_user: UserInDB = Depends(get_current_user)):
    """Отримати рекомендацію за ID щоденного обліку (РЕАЛЬНИЙ MS SQL SELECT)."""

    found_rec = await mssql_select_recommendation_by_log_id(log_id)

    if found_rec:
        return found_rec

    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Recommendation for Log ID {log_id} not found")


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8002)