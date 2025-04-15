"""
Модуль для совместимости со старыми скриптами.
Экспортирует Flask-app для использования с gunicorn в workflows.
"""
import logging
from flask_app import app

# Настройка логирования
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Для совместимости с gunicorn в workflows
# gunicorn --bind 0.0.0.0:5000 --reuse-port --reload main:app