#!/bin/bash
# Скрипт для запуска FastAPI через uvicorn
echo "Запуск FastAPI приложения через uvicorn..."
uvicorn fastapi_app:app --host 0.0.0.0 --port 5000 --reload
