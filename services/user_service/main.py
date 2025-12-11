from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
import uvicorn
from datetime import timedelta
from models import UserCreate, User, Token, UserInDB
from hashing import verify_password # <--- НОВИЙ ІМПОРТ
from security import (
    create_access_token,
    get_current_user,
    ACCESS_TOKEN_EXPIRE_MINUTES,
)
# ВИПРАВЛЕНО: Додаємо init_db до імпорту з sql_client
from sql_client import mssql_select_user_by_email, mssql_insert_new_user, init_db # <--- ДОДАНО init_db
app = FastAPI(title="User Service - Auth & Registration")

@app.on_event("startup")
async def startup_event():
    print(" [i] Initializing MS SQL Database...")
    await init_db() # Тепер функція знайдена

@app.post("/api/v1/users/register", response_model=User, status_code=status.HTTP_201_CREATED)
async def register_user(user_data: UserCreate):
    """Реєстрація нового користувача (виконує реальний MS SQL INSERT)."""

    if await mssql_select_user_by_email(user_data.email):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )

    db_user = await mssql_insert_new_user(user_data)

    return User(**db_user.model_dump())

@app.post("/api/v1/users/token", response_model=Token)
async def login_for_access_token(form_data: OAuth2PasswordRequestForm = Depends()):
    """Видача JWT токена при успішному вході (виконує реальний MS SQL SELECT)."""

    user_data = await mssql_select_user_by_email(form_data.username)

    # ... (Решта логіки входу) ...
    if not user_data or not verify_password(form_data.password, user_data.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user_data.email, "role": user_data.role},
        expires_delta=access_token_expires
    )

    return {"access_token": access_token, "token_type": "bearer"}

@app.get("/api/v1/users/me", response_model=User)
async def read_users_me(current_user: UserInDB = Depends(get_current_user)):
    """Отримання даних про поточного користувача (захищено)."""
    return User(**current_user.model_dump())


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)