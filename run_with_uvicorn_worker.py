#!/usr/bin/env python3
"""
Скрипт для запуска FastAPI через Gunicorn с использованием UvicornWorker.
Для использования в workflows Replit.
"""
import os
import subprocess
import logging

# Настройка логирования
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", 
    level=logging.INFO
)
logger = logging.getLogger(__name__)

def main():
    """
    Запускает FastAPI через gunicorn с uvicorn-worker.
    """
    logger.info("Запуск FastAPI через Gunicorn с UvicornWorker...")
    
    port = os.environ.get("PORT", "5000")
    cmd = [
        "gunicorn",
        "--bind", f"0.0.0.0:{port}",
        "--worker-class", "uvicorn.workers.UvicornWorker",
        "--timeout", "120",
        "--reload",
        "main:app"
    ]
    
    try:
        logger.info(f"Выполняю команду: {' '.join(cmd)}")
        process = subprocess.Popen(cmd)
        process.wait()
    except KeyboardInterrupt:
        logger.info("Получен сигнал прерывания, завершаю работу...")
    except Exception as e:
        logger.error(f"Ошибка при запуске Gunicorn: {e}")
        raise

if __name__ == "__main__":
    main()