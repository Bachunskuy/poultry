from pydantic import BaseModel, Field
from typing import Optional, Literal
from datetime import datetime

ResourceType = Literal["feed", "water", "vaccine", "electricity", "other"]

class UserInDB(BaseModel):
    email: str
    hashed_password: Optional[str] = None
    full_name: str = ""
    is_active: bool = True
    role: str = "farmer"

    class Config:
        from_attributes = True

class TokenData(BaseModel):
    email: Optional[str] = None
    role: Optional[str] = None
class Resource(BaseModel):
    id: Optional[int] = None
    name: str = Field(..., description="Назва ресурсу (наприклад, Комбікорм 'Старт')")
    resource_type: ResourceType = Field(..., description="Тип ресурсу")
    unit: str = Field(..., description="Одиниця виміру (кг, літри, кВт/год)")
    current_stock: float = Field(..., ge=0, description="Поточний залишок")

    class Config:
        from_attributes = True


class ResourceCreate(BaseModel):
    name: str
    resource_type: ResourceType
    unit: str
    current_stock: float = 0.0


class Transaction(BaseModel):
    id: Optional[int] = None
    resource_id: int
    quantity_change: float = Field(..., description="Кількість зміни (+ для поповнення, - для витрати)")
    transaction_type: Literal["inbound", "outbound"]
    batch_id: Optional[int] = Field(None, description="ID партії, для якої витрачено ресурс (якщо є)")
    timestamp: datetime = Field(default_factory=datetime.utcnow)

    class Config:
        from_attributes = True