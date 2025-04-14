#!/usr/bin/env python3
"""
Скрипт для запуска FastAPI приложения через Uvicorn.
Для использования в workflows Replit.
"""
import os
import uvicorn

def main():
    """
    Запускает FastAPI через uvicorn с оптимальными настройками.
    """
    port = int(os.environ.get("PORT", 5000))
    uvicorn.run(
        "main_web:app",
        host="0.0.0.0",
        port=port,
        reload=True,
        log_level="info"
    )

if __name__ == "__main__":
    main()