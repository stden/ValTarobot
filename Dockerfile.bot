FROM python:3.13-slim

WORKDIR /app

# Установка зависимостей
COPY requirements-lightsail.txt .
RUN pip install --no-cache-dir -r requirements-lightsail.txt

# Копирование исходного кода
COPY . .

# Открытие порта для FastAPI
EXPOSE 8000

# Запуск бота
CMD ["python", "main.py"]