"""
Точка входа для веб-приложения Tarot Bot.

Для запуска через Gunicorn: gunicorn --bind 0.0.0.0:5000 main:app
"""
import logging

# Настройка логирования
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# По умолчанию запускаем и бота, и FastAPI в разных потоках
import asyncio
import threading
from os import environ

import uvicorn

from bot import run_bot
from fastapi_app import app as fastapi_app


def start_fastapi():
    port = int(environ.get("FASTAPI_PORT", 8080))
    logger.info(f"FastAPI запускается на порту {port}")
    uvicorn.run(fastapi_app, host="0.0.0.0", port=port, log_level="info")


# Запускаем FastAPI в отдельном потоке
fastapi_thread = threading.Thread(target=start_fastapi)
fastapi_thread.daemon = True  # Поток завершится, когда завершится основной
fastapi_thread.start()

# Проверяем наличие лок-файла перед запуском
import os

from bot import LOCK_FILE

# Удаляем старый лок-файл, если он существует
if os.path.exists(LOCK_FILE):
    try:
        os.remove(LOCK_FILE)
        logger.info(f"Удален старый лок-файл: {LOCK_FILE}")
    except Exception as e:
        logger.error(f"Ошибка при удалении старого лок-файла: {e}")

# Запускаем бота в основном потоке без принудительного флага
logger.info("Запуск Telegram-бота в основном потоке...")
asyncio.run(run_bot(force=False))
