"""
ASGI-приложение для запуска FastAPI с Uvicorn.
"""
from main_web import app

# Для использования с uvicorn
application = app

# Для использования с gunicorn + uvicorn worker
# gunicorn -k uvicorn.workers.UvicornWorker asgi:application