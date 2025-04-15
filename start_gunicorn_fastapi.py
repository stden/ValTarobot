#!/usr/bin/env python3
"""
Скрипт для запуска FastAPI через Gunicorn с использованием Uvicorn worker.
Для использования в workflows Replit.
"""
import os
import subprocess
import sys

def main():
    """
    Запускает FastAPI через gunicorn с uvicorn-worker.
    """
    port = os.environ.get("PORT", "5000")
    cmd = [
        "gunicorn",
        "--bind", f"0.0.0.0:{port}",
        "--workers", "1",
        "--worker-class", "uvicorn.workers.UvicornWorker",
        "--reload",
        "asgi:application"
    ]
    
    print(f"Запуск FastAPI на порту {port} через Gunicorn с Uvicorn worker...")
    subprocess.run(cmd, check=True)

if __name__ == "__main__":
    main()