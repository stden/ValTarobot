#!/bin/bash

# Скрипт для запуска FastAPI через uvicorn
echo "Запуск FastAPI на порту 8080..."
uvicorn fastapi_app:app --host 0.0.0.0 --port 8080 --reload
