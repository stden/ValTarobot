#!/usr/bin/env python3
"""
Скрипт для запуска FastAPI с помощью uvicorn.
Используется для запуска через workflow.
Этот скрипт должен быть исполняемым.
"""
import os
import sys
import subprocess

# Получаем путь к uvicorn
uvicorn_path = subprocess.check_output(['which', 'uvicorn']).decode('utf-8').strip()

# Формируем команду для запуска
command = [
    uvicorn_path,
    "app:app",
    "--host", "0.0.0.0",
    "--port", "5000",
    "--reload"
]

print(f"Запуск: {' '.join(command)}")

# Запускаем процесс
os.execv(uvicorn_path, command)