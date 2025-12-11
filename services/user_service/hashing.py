import bcrypt  # <--- НОВА БІБЛІОТЕКА
import os

# Визначаємо кількість раундів хешування
BCRYPT_ROUNDS = os.environ.get("BCRYPT_ROUNDS", 12)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Перевіряє відповідність пароля хешу."""
    # bcrypt вимагає байти для порівняння
    plain_bytes = plain_password.encode('utf-8')
    hashed_bytes = hashed_password.encode('utf-8')

    # Використовуємо checkpw() для безпечного порівняння
    try:
        return bcrypt.checkpw(plain_bytes, hashed_bytes)
    except ValueError:
        # Може статися, якщо хеш пошкоджений або має неправильний формат
        return False


def get_password_hash(password: str) -> str:
    """Генерує хеш пароля, використовуючи прямий bcrypt."""
    # bcrypt автоматично обрізає пароль, якщо він довший за 72 байти.
    password_bytes = password.encode('utf-8')

    # Генеруємо соль і хешуємо
    salt = bcrypt.gensalt(rounds=BCRYPT_ROUNDS)
    hashed = bcrypt.hashpw(password_bytes, salt)

    # Повертаємо хеш як рядок
    return hashed.decode('utf-8')