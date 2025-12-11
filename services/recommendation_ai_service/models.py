from pydantic import BaseModel, Field
from typing import Optional, Dict
from datetime import datetime, date

class UserInDB(BaseModel):
    email: str
    hashed_password: Optional[str] = None
    full_name: str = ""
    is_active: bool = True
    role: str = "farmer"

    class Config:
        from_attributes = True

# --- 1. Модель Вхідної Події (DailyLog Created) ---
# Повинна точно відповідати DailyLogEvent у Livestock Service
class DailyLogEvent(BaseModel):
    event_type: str = "DailyLogCreated"
    log_id: int
    batch_id: int
    metrics: Dict[str, float]
    created_at_utc: str


# --- 2. Модель Рекомендації для збереження в БД ---
class Recommendation(BaseModel):
    id: Optional[int] = None
    log_id: int = Field(..., description="ID щоденного обліку, який спричинив рекомендацію")
    batch_id: int

    # Результат роботи AI
    status: str = Field(..., description="Статус рекомендації (OK, WARNING, CRITICAL)")
    message: str = Field(..., description="Текст рекомендації або діагнозу")
    created_at: datetime = Field(default_factory=datetime.utcnow)

    class Config:
        from_attributes = True


class TokenData(BaseModel):
    email: Optional[str] = None
    role: Optional[str] = None