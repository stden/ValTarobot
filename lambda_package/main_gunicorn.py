"""
Модуль для запуска FastAPI через Gunicorn с использованием Uvicorn worker.
"""
from main_web import app

# Экспортируем приложение для использования с gunicorn + uvicorn worker
application = app