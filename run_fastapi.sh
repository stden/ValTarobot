#!/bin/bash

# Скрипт для запуска FastAPI через uvicorn
echo "Запуск FastAPI на порту 5000..."
uvicorn main_web:app --host 0.0.0.0 --port 5000 --reload