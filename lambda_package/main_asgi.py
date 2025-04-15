"""
Этот файл служит точкой входа для запуска FastAPI через uvicorn.
Он импортирует приложение из main_web.py и запускает его через uvicorn.
"""
import uvicorn
import logging
from main_web import app

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

if __name__ == "__main__":
    logger.info("Запуск FastAPI через uvicorn")
    uvicorn.run("main_web:app", host="0.0.0.0", port=5000, reload=True)