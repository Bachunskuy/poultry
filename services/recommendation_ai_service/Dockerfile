# =================================================================
# ОДНОСТАДІЙНА ЗБІРКА (для гарантованої роботи MSSQL ODBC)
# =================================================================
FROM python:3.11-slim

WORKDIR /app

# 1. Встановлення необхідних утиліт та драйвера MS SQL ODBC
# Усі інструменти збірки та драйвери встановлюються в цьому ж образі
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
    build-essential \
    unixodbc-dev \
    libodbc2 \
    curl \
    gnupg2 \
    # Додавання ключа GPG Microsoft та репозиторію
    && curl -fsSL https://packages.microsoft.com/keys/microsoft.asc | gpg --dearmor > /usr/share/keyrings/microsoft.gpg \
    && echo "deb [signed-by=/usr/share/keyrings/microsoft.gpg] https://packages.microsoft.com/debian/11/prod bullseye main" > /etc/apt/sources.list.d/mssql-release.list \
    && apt-get update \
    && ACCEPT_EULA=Y apt-get install -y msodbcsql17 mssql-tools \
    # Очищення кешу (мінімізуємо, але не повністю, як у multi-stage)
    && rm -rf /var/lib/apt/lists/*

# 2. Встановлення Python-бібліотек
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 3. КОПІЮВАННЯ КОДУ
COPY . .

# 4. ФІНАЛЬНЕ ОНОВЛЕННЯ (Для гарантії знаходження драйвера)
# ldconfig потрібен після встановлення libmsodbcsql17
RUN ldconfig

# 5. Визначення порту
EXPOSE 8000