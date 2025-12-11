from datetime import datetime, timedelta
from typing import Optional, Dict
from jose import JWTError, jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
# Локальний імпорт моделей (з тієї ж папки)
from models import TokenData, UserInDB
import os
# Локальний імпорт клієнта MS SQL та хешування
from sql_client import mssql_select_user_by_email


# --- Налаштування JWT ---
SECRET_KEY = os.environ.get("JWT_SECRET_KEY", "your-super-secret-key-12345")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

# Схема для вилучення токена з заголовка "Authorization: Bearer <token>"
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="api/v1/users/token")


# --- Утиліти для JWT ---

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """Створює JWT токен."""
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)

    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt


# --- Залежність FastAPI для Аутентифікації ---

async def get_current_user(token: str = Depends(oauth2_scheme)) -> UserInDB:
    """
    Використовується як залежність (Depends) для захисту роутів.
    Перевіряє токен та повертає об'єкт користувача з БД.
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        # 1. Декодування та валідація токена
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        email: str = payload.get("sub")
        role: str = payload.get("role")
        if email is None or role is None:
            raise credentials_exception

        token_data = TokenData(email=email, role=role) # Використовуємо TokenData

    except JWTError:
        # Помилка декодування, недійсний токен
        raise credentials_exception

    # 2. Пошук користувача в БД (ЧЕРЕЗ MS SQL КЛІЄНТ)
    # Змінюємо get_user_by_email_db на mssql_select_user_by_email
    user = await mssql_select_user_by_email(email=token_data.email) 
    if user is None:
        raise credentials_exception

    return user