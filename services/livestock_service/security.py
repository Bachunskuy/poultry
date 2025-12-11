from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from models import UserInDB, TokenData # Використовуйте свої локальні моделі
import os

# КОНСТАНТИ
SECRET_KEY = os.environ.get("JWT_SECRET_KEY", "your-super-secret-key-12345")
ALGORITHM = "HS256"
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="api/v1/users/token")


async def get_current_user(token: str = Depends(oauth2_scheme)) -> UserInDB:
    """
    Використовується для валідації токена, використовуючи той самий SECRET_KEY,
    що й User Service.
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

        # У реальному проекті тут був би HTTP-виклик до User Service /users/me
        # Але для простоти ми лише декодуємо токен і створюємо об'єкт користувача:
        return UserInDB(
            email=email,
            role=role,

            # Додайте інші необхідні поля з токена, якщо вони є
            hashed_password=""
        )

    except JWTError:
        raise credentials_exception