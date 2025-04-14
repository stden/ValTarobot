"""
Модуль для создания WSGI приложения, которое подходит для gunicorn.
Использует FastAPI вместо устаревшего Flask.
"""
import logging
from fastapi_app import app

# Настройка логирования
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Это приложение будет использоваться gunicorn как WSGI приложение
application = app
