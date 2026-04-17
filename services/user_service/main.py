from fastapi import FastAPI, HTTPException, status, Depends
from fastapi.security import OAuth2PasswordRequestForm
from models import UserCreate, UserResponse, Token
from sql_client import init_db, AsyncSessionLocal, UserTable, get_user_by_username, get_user_by_email
from security import hash_password, verify_password, create_access_token
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="Poultry Farm User Service")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Дозволити всі джерела
    allow_credentials=True,
    allow_methods=["*"],  # Дозволити всі методи (GET, POST, OPTIONS, etc.)
    allow_headers=["*"],  # Дозволити всі заголовки
)

@app.on_event("startup")
async def startup():
    await init_db()

@app.post("/api/v1/register", response_model=UserResponse)
async def register(user_in: UserCreate):
    # Перевірка чи юзер вже існує
    if await get_user_by_username(user_in.username) or await get_user_by_email(user_in.email):
        raise HTTPException(status_code=400, detail="User with this username or email already exists")
    
    new_user = UserTable(
        company_name=user_in.company_name,
        first_name=user_in.first_name,
        last_name=user_in.last_name,
        phone=user_in.phone,
        email=user_in.email,
        username=user_in.username,
        hashed_password=hash_password(user_in.password),
        role="manager" # Перша реєстрація завжди керівник
    )

    async with AsyncSessionLocal() as session:
        session.add(new_user)
        await session.commit()
        await session.refresh(new_user)
        return new_user

@app.post("/api/v1/login", response_model=Token)
async def login(form_data: OAuth2PasswordRequestForm = Depends()):
    user = await get_user_by_username(form_data.username)
    
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password"
        )
    
    token = create_access_token(data={"sub": user.username, "role": user.role})
    return {"access_token": token, "token_type": "bearer"}