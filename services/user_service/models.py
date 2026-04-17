from pydantic import BaseModel, EmailStr, Field
from typing import Optional

class UserCreate(BaseModel):
    company_name: str = Field(..., description="Назва фірми")
    first_name: str = Field(..., description="Ім'я")
    last_name: str = Field(..., description="Прізвище")
    phone: str = Field(..., description="Номер телефону")
    email: EmailStr = Field(..., description="Електронна пошта")
    username: str = Field(..., description="Логін для входу")
    password: str = Field(..., min_length=8, description="Пароль")

class UserResponse(BaseModel):
    id: int
    username: str
    email: str
    role: str
    company_name: str

    class Config:
        from_attributes = True

class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"