import os
import hashlib
import secrets
from datetime import datetime, timedelta
from jose import jwt

# Налаштування
SECRET_KEY = os.environ.get("JWT_SECRET_KEY", "poultry-secret-123")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 600

def hash_password(password: str) -> str:
    """Хешування: сіль (salt) + пароль через SHA-256"""
    salt = secrets.token_hex(8)
    # Створюємо надійний хеш
    hash_obj = hashlib.sha256(f"{salt}{password}".encode('utf-8'))
    return f"{salt}${hash_obj.hexdigest()}"

def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Порівняння введеного пароля з тим, що в базі"""
    try:
        salt, stored_hash = hashed_password.split("$")
        hash_obj = hashlib.sha256(f"{salt}{plain_password}".encode('utf-8'))
        return hash_obj.hexdigest() == stored_hash
    except Exception:
        return False

def create_access_token(data: dict):
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)