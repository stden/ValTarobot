"""
AWS Lambda handler для административного интерфейса Tarot Bot.
Реализует API для управления текстами бота и другими настройками.
"""
import os
import json
import logging
import base64
from typing import Dict, Any, Optional, Union

import boto3
import mangum
from fastapi import FastAPI, Request, Depends, HTTPException, status
from fastapi.responses import JSONResponse, HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from pydantic import BaseModel
import secrets

from main_web import create_app, BotTextUpdate

# Настройка логирования
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=getattr(logging, os.environ.get("LOG_LEVEL", "INFO"))
)
logger = logging.getLogger(__name__)

# SSM для получения секретов
try:
    ssm = boto3.client('ssm')
except Exception as e:
    logger.warning(f"Не удалось создать клиент SSM: {e}")
    ssm = None

def get_secret(name):
    """Получает секрет из AWS Parameter Store."""
    # Если мы в локальной среде, возвращаем значение из переменных окружения
    if ssm is None or 'AWS_LAMBDA_FUNCTION_NAME' not in os.environ:
        return os.environ.get(name)
    
    try:
        response = ssm.get_parameter(
            Name=name,
            WithDecryption=True
        )
        return response['Parameter']['Value']
    except Exception as e:
        logger.error(f"Ошибка при получении секрета {name}: {e}")
        # Пробуем получить из переменных окружения, если не нашли в SSM
        return os.environ.get(name)

# Получение имени пользователя и пароля для базовой аутентификации
ADMIN_USERNAME = get_secret("ADMIN_USERNAME") or "admin"
ADMIN_PASSWORD = get_secret("ADMIN_PASSWORD") or "password"

logger.info(f"Initializing admin Lambda handler...")

# Создание FastAPI приложения
app = create_app()

# Добавление простой базовой аутентификации
security = HTTPBasic()

def get_current_username(credentials: HTTPBasicCredentials = Depends(security)):
    """Проверка учетных данных для базовой аутентификации."""
    correct_username = secrets.compare_digest(credentials.username, ADMIN_USERNAME)
    correct_password = secrets.compare_digest(credentials.password, ADMIN_PASSWORD)
    
    if not (correct_username and correct_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Неверное имя пользователя или пароль",
            headers={"WWW-Authenticate": "Basic"},
        )
    return credentials.username

# Обертка для всех запросов для проверки аутентификации
@app.middleware("http")
async def auth_middleware(request: Request, call_next):
    """Middleware для проверки аутентификации."""
    # Пропускаем проверку аутентификации для статических файлов
    if request.url.path.startswith("/static"):
        return await call_next(request)
    
    # Проверяем авторизацию для остальных запросов
    try:
        auth_header = request.headers.get("Authorization")
        if not auth_header:
            return JSONResponse(
                status_code=status.HTTP_401_UNAUTHORIZED,
                content={"detail": "Требуется аутентификация"},
                headers={"WWW-Authenticate": "Basic"},
            )
        
        # Простая проверка базовой аутентификации
        auth_type, auth_value = auth_header.split(" ", 1)
        if auth_type.lower() != "basic":
            return JSONResponse(
                status_code=status.HTTP_401_UNAUTHORIZED,
                content={"detail": "Поддерживается только Basic аутентификация"},
                headers={"WWW-Authenticate": "Basic"},
            )
        
        # Декодирование учетных данных
        credentials = base64.b64decode(auth_value).decode("utf-8")
        username, password = credentials.split(":", 1)
        
        # Проверка учетных данных
        if not (secrets.compare_digest(username, ADMIN_USERNAME) and 
                secrets.compare_digest(password, ADMIN_PASSWORD)):
            return JSONResponse(
                status_code=status.HTTP_401_UNAUTHORIZED,
                content={"detail": "Неверное имя пользователя или пароль"},
                headers={"WWW-Authenticate": "Basic"},
            )
    except Exception as e:
        logger.error(f"Ошибка аутентификации: {e}")
        return JSONResponse(
            status_code=status.HTTP_401_UNAUTHORIZED,
            content={"detail": "Ошибка аутентификации"},
            headers={"WWW-Authenticate": "Basic"},
        )
    
    # Если аутентификация успешна, продолжаем обработку запроса
    return await call_next(request)

# Создание Mangum обработчика для интеграции с AWS Lambda
handler = mangum.Mangum(app)

def lambda_handler(event, context):
    """
    AWS Lambda handler для административного интерфейса.
    
    Args:
        event: Событие Lambda
        context: Контекст Lambda
        
    Returns:
        dict: Ответ Lambda
    """
    logger.info("Admin Lambda function invoked")
    
    # Handle CloudFront cache control
    is_cloudfront = 'CloudFront-Forwarded-Proto' in event.get('headers', {})
    
    response = handler(event, context)
    
    # Add cache control headers for CloudFront
    if is_cloudfront:
        # Add appropriate cache control headers
        if 'headers' not in response:
            response['headers'] = {}
        
        # Set caching based on resource type
        path = event.get('path', '')
        if path.startswith('/static'):
            # Cache static files for 1 day
            response['headers']['Cache-Control'] = 'public, max-age=86400'
        elif path.startswith('/api'):
            # No caching for API endpoints
            response['headers']['Cache-Control'] = 'no-store, no-cache, must-revalidate'
        else:
            # Cache HTML pages for 1 hour
            response['headers']['Cache-Control'] = 'public, max-age=3600'
    
    return response