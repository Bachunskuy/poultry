from pydantic import BaseModel, Field
from typing import Optional, Literal
from datetime import datetime

ResourceType = Literal["feed", "water", "vaccine", "electricity", "other"]

class UserInDB(BaseModel):
    # Ці поля повинні відповідати тому, що ви отримуєте з токена або з User Service
    email: str
    hashed_password: Optional[str] = None # Не обов'язково, але потрібно для сумісності з User Service
    full_name: str = ""
    is_active: bool = True
    role: str = "farmer"

    class Config:
        from_attributes = True

# Модель для даних, закодованих у JWT токені
class TokenData(BaseModel):
    email: Optional[str] = None
    role: Optional[str] = None
# 1. Модель для ресурсу (запасу)
class Resource(BaseModel):
    id: Optional[int] = None
    name: str = Field(..., description="Назва ресурсу (наприклад, Комбікорм 'Старт')")
    resource_type: ResourceType = Field(..., description="Тип ресурсу")
    unit: str = Field(..., description="Одиниця виміру (кг, літри, кВт/год)")
    current_stock: float = Field(..., ge=0, description="Поточний залишок")

    class Config:
        from_attributes = True


# 2. Модель для створення/оновлення ресурсу
class ResourceCreate(BaseModel):
    name: str
    resource_type: ResourceType
    unit: str
    current_stock: float = 0.0


# 3. Модель для обліку транзакції (витрати/поповнення)
class Transaction(BaseModel):
    id: Optional[int] = None
    resource_id: int
    quantity_change: float = Field(..., description="Кількість зміни (+ для поповнення, - для витрати)")
    transaction_type: Literal["inbound", "outbound"]
    batch_id: Optional[int] = Field(None, description="ID партії, для якої витрачено ресурс (якщо є)")
    timestamp: datetime = Field(default_factory=datetime.utcnow)

    class Config:
        from_attributes = True