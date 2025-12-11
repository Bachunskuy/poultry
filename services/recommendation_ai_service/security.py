from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from models import UserInDB, TokenData # Абсолютний імпорт локальних моделей
import os

# КОНСТАНТИ (Повинні збігатися з User Service)
SECRET_KEY = os.environ.get("JWT_SECRET_KEY", "your-super-secret-key-12345")
ALGORITHM = "HS256"
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="api/v1/users/token")


async def get_current_user(token: str = Depends(oauth2_scheme)) -> UserInDB:
    """
    Декодує токен JWT для використання в роутах Livestock Service.
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        email: str = payload.get("sub")
        role: str = payload.get("role")
        if email is None or role is None:
            raise credentials_exception

        # Повертаємо об'єкт UserInDB, який очікує FastAPI
        return UserInDB(
            email=email,
            role=role,
            # Оскільки ми не перевіряємо DB, ми повинні надати заглушку для хешу
            hashed_password=""
        )

    except JWTError:
        raise credentials_exception