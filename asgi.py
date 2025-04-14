from main import app

# Это позволит gunicorn запустить приложение FastAPI
# Изначальное использование: gunicorn -k uvicorn.workers.UvicornWorker asgi:app