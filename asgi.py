"""
Этот файл служит точкой входа для ASGI-серверов (uvicorn, hypercorn и т.д.) для работы с FastAPI.
"""
from main_web import app

# Это позволит запустить приложение FastAPI через протокол ASGI
# Используется для запуска: uvicorn asgi:app или gunicorn -k uvicorn.workers.UvicornWorker asgi:app