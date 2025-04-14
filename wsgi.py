"""
Этот файл служит точкой входа для gunicorn.
Он инициализирует приложение FastAPI, которое будет использоваться веб-сервером.
"""

# Импортируем FastAPI приложение
from wsgi_app import app

# Это позволит gunicorn запустить приложение FastAPI
# Изначальное использование: gunicorn -k uvicorn.workers.UvicornWorker wsgi:app