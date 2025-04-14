#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Точка входа для AWS Elastic Beanstalk.
Запускает FastAPI-приложение и административный интерфейс.
"""

import os
import logging
from fastapi import FastAPI, Request, Response, HTTPException
from fastapi.responses import JSONResponse, RedirectResponse
from fastapi.middleware.wsgi import WSGIMiddleware
from dotenv import load_dotenv
import json

# Загрузка переменных окружения
load_dotenv()

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('/var/log/tarot-bot/app.log')
    ]
)
logger = logging.getLogger(__name__)

# Импорт FastAPI-приложения
from main_web import app as admin_app

# Создание FastAPI-приложения
application = FastAPI(title="Tarot Bot Application")

# Конфигурация для DynamoDB
os.environ['AWS_REGION'] = os.environ.get('APP_REGION', 'eu-north-1')
os.environ['USE_DYNAMODB'] = os.environ.get('USE_DYNAMODB', 'True')
os.environ['DYNAMODB_ENDPOINT'] = os.environ.get('DYNAMODB_ENDPOINT', '')

# Проверка наличия токена Telegram
if not os.environ.get('TELEGRAM_TOKEN'):
    logger.error("TELEGRAM_TOKEN не установлен!")

# Проверка наличия API ключа OpenAI
if not os.environ.get('OPENAI_API_KEY'):
    logger.error("OPENAI_API_KEY не установлен!")

# Маршруты для проверки состояния
@application.get('/health')
async def health():
    """Проверка работоспособности приложения."""
    return {"status": "healthy"}

@application.get('/')
async def index():
    """Перенаправление на административный интерфейс."""
    return RedirectResponse(url="/admin")

# Маршрут для административного интерфейса
@application.get('/admin')
async def admin_index(request: Request):
    """Административный интерфейс."""
    return await admin_app.index(request)

# Обработка webhook от Telegram
@application.post('/webhook')
async def webhook(request: Request):
    """Обработка webhook от Telegram."""
    try:
        update = await request.json()
        logger.info(f"Получено обновление: {update.get('update_id')}")

        # Здесь должна быть обработка обновления от Telegram
        # В реальном приложении это будет перенаправлено на бота

        return {"status": "success"}
    except json.JSONDecodeError:
        raise HTTPException(status_code=400, detail="Invalid JSON")
    except Exception as e:
        logger.error(f"Ошибка при обработке webhook: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Добавляем административное приложение как подприложение
application.mount("/admin-api", admin_app)

if __name__ == '__main__':
    # Запуск приложения
    import uvicorn
    port = int(os.environ.get('PORT', 5000))
    uvicorn.run("application:application", host="0.0.0.0", port=port, reload=True)
