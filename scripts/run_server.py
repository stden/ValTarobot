#!/usr/bin/env python3
"""
Скрипт для запуска FastAPI с использованием uvicorn.
Этот скрипт используется для запуска через workflow.
"""
import os

import uvicorn


def main():
    """Запускает FastAPI через uvicorn."""
    port = int(os.environ.get("PORT", 5000))
    uvicorn.run("fastapi_app:app", host="0.0.0.0", port=port, reload=True)

if __name__ == "__main__":
    main()
