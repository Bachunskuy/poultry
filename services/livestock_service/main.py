from fastapi import FastAPI, status, Depends, HTTPException
import uvicorn
from starlette.concurrency import run_in_threadpool
from datetime import datetime
from models import DailyLogCreate, DailyLog, DailyLogEvent
from producer import publish_to_rabbitmq
from sql_client import mssql_insert_daily_log, mssql_select_daily_log, init_db  # <-- НОВИЙ ІМПОРТ MS SQL
from security import get_current_user
from models import UserInDB

app = FastAPI(title="Livestock Service - Daily Metrics (MS SQL)")

@app.on_event("startup")
async def startup_event():
    print(" [i] Initializing MS SQL Livestock Database...")
    await init_db()

@app.post("/api/v1/daily-logs/", response_model=DailyLog, status_code=status.HTTP_201_CREATED)
async def create_daily_log(
        log_data: DailyLogCreate,
        current_user: UserInDB = Depends(get_current_user)
):

    created_log = await mssql_insert_daily_log(log_data)

    metrics_payload = {
        "temperature_celsius": created_log.temperature_celsius,
        "humidity_percent": created_log.humidity_percent,
        "water_consumption_liters": created_log.water_consumption_liters,
        "feed_consumption_kg": created_log.feed_consumption_kg,
        "mortality_count": created_log.mortality_count,
        "avg_weight_g": created_log.avg_weight_g
    }

    event = DailyLogEvent(
        log_id=created_log.id,
        batch_id=created_log.batch_id,
        metrics=metrics_payload,
        created_at_utc=datetime.utcnow().isoformat()
    )

    await run_in_threadpool(publish_to_rabbitmq, event)

    return created_log


@app.get("/api/v1/daily-logs/{log_id}", response_model=DailyLog)
async def get_daily_log(log_id: int, current_user: UserInDB = Depends(get_current_user)):

    log_data = await mssql_select_daily_log(log_id)

    if log_data:
        return log_data

    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Daily Log not found")

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8001)