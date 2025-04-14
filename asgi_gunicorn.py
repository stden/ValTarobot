"""
Обертка для запуска ASGI-приложения через Gunicorn с использованием uvicorn.workers.UvicornWorker
"""
from main_web import app

# Для использования с gunicorn
# gunicorn -k uvicorn.workers.UvicornWorker asgi_gunicorn:app
application = app