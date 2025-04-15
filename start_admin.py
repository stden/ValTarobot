"""
Скрипт для запуска административного интерфейса Tarot Bot.
"""
import uvicorn
from fastapi_app import app

if __name__ == "__main__":
    """
    Запуск административного интерфейса на порту 5000.
    """
    print("Запуск административного интерфейса Tarot Bot...")
    uvicorn.run(app, host="0.0.0.0", port=5000, log_level="info")