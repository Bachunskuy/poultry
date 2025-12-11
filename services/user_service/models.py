from pydantic import BaseModel, EmailStr, Field
from typing import Optional

# Сутність користувача, як вона зберігається в БД (включає хеш пароля)
class UserInDB(BaseModel):
    id: Optional[int] = None
    email: EmailStr = Field(..., description="Унікальна електронна пошта")
    hashed_password: str = Field(..., description="Захешований пароль")
    full_name: str = Field(..., description="Повне ім'я користувача")
    is_active: bool = True
    role: str = "farmer" # Роль для авторизації

    class Config:
        from_attributes = True

# Модель для створення нового користувача (для роуту реєстрації)
class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=8, description="Пароль (мінімум 8 символів)")
    full_name: str

# Модель для відображення користувача (без пароля)
class User(BaseModel):
    id: int
    email: EmailStr
    full_name: str
    is_active: bool
    role: str

# Модель для входу (для OAuth2PasswordRequestForm)
class UserLogin(BaseModel):
    email: EmailStr
    password: str

# Модель для JWT токенів (відповідь при логіні)
class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"

# Модель даних, які зберігаються в JWT токені
class TokenData(BaseModel):
    email: Optional[str] = None
    role: Optional[str] = None