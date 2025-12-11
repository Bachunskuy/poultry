from pydantic import BaseModel, Field, EmailStr
from typing import Optional, Dict
from datetime import date


# 1. Сутність для щоденного обліку (для прийому даних від користувача)
class DailyLogCreate(BaseModel):
    batch_id: int = Field(..., description="ID партії птиці")
    log_date: date = Field(..., description="Дата обліку (YYYY-MM-DD)")

    # Ключові показники
    temperature_celsius: float = Field(..., ge=15.0, description="Середня температура в пташнику")
    humidity_percent: float = Field(..., ge=0, le=100, description="Середня вологість (%)")
    water_consumption_liters: float = Field(..., ge=0, description="Споживання води за добу")
    feed_consumption_kg: float = Field(..., ge=0, description="Споживання корму за добу")
    mortality_count: int = Field(..., ge=0, description="Кількість загиблої птиці (падіж)")
    avg_weight_g: float = Field(..., ge=0, description="Середня вага птиці (грами)")


# 2. Сутність для відповіді (включає ID після збереження)
class DailyLog(DailyLogCreate):
    id: int

    class Config:
        from_attributes = True

    # 3. Сутність для повідомлення (Event), яке надсилається в RabbitMQ


class DailyLogEvent(BaseModel):
    event_type: str = "DailyLogCreated"  # Тип події
    log_id: int
    batch_id: int
    # Надсилаємо всі метрики, які потрібні AI сервісу
    metrics: Dict[str, float]

    # Додамо час створення події для трасування
    created_at_utc: str

class UserInDB(BaseModel):
    id: Optional[int] = None
    email: EmailStr = Field(..., description="Унікальна електронна пошта")
    hashed_password: str = Field(..., description="Захешований пароль")
    # ЗМІНА: Робимо full_name необов'язковим, якщо його немає в токені
    full_name: Optional[str] = "farmer" # <--- ЗМІНА ТУТ
    is_active: bool = True
    role: str = "farmer" # Роль для авторизації

    class Config:
        from_attributes = True

class TokenData(BaseModel):
    email: Optional[str] = None
    role: Optional[str] = None