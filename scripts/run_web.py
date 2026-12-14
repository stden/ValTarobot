"""
Скрипт для запуска FastAPI с помощью uvicorn.
Используется для запуска через workflow.
"""
import logging

# Настраиваем логирование
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", 
    level=logging.INFO
)
logger = logging.getLogger(__name__)

if __name__ == "__main__":
    import uvicorn
    logger.info("Запуск FastAPI приложения через uvicorn...")
    uvicorn.run("app:app", host="0.0.0.0", port=5000, reload=True)