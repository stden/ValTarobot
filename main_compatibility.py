"""
Модуль для совместимости со старыми скриптами и предоставления API для мини-приложения.
Экспортирует FastAPI-app для использования с uvicorn в workflows.
"""
import logging
import os
import httpx
from typing import Optional, Dict, Any, List

from fastapi import FastAPI, Request, Response, HTTPException, Depends
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.background import BackgroundTask
from starlette.middleware.base import BaseHTTPMiddleware

# Настройка логирования
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", 
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Создаем FastAPI приложение для совместимости
app = FastAPI(
    title="Tarot Bot Compatibility Layer",
    description="Совместимость со старыми скриптами и API для мини-приложения"
)

# Настраиваем шаблоны и статические файлы
templates = Jinja2Templates(directory="mini-app/dist")
app.mount("/assets", StaticFiles(directory="mini-app/dist/assets"), name="assets")

# FastAPI работает на порту 8001 через telegramBot workflow
FASTAPI_PORT = os.environ.get("FASTAPI_PORT", "8001")
FASTAPI_URL = f"http://localhost:{FASTAPI_PORT}"

# Функция для инициализации приложения
async def initialize_app():
    """
    Инициализирует приложение.
    """
    try:
        # Импортируем функции инициализации
        from dynamo_models import CardModel, BotTextModel, init_dynamodb
        from dynamo_tarot_data import initialize_cards

        # Инициализируем базу данных
        init_dynamodb()
        logger.info("База данных инициализирована")

        # Проверяем, есть ли карты Таро в базе данных
        cards_exist = False
        try:
            for _ in CardModel.scan(limit=1):
                cards_exist = True
                break
        except Exception as e:
            logger.error(f"Ошибка при проверке карт Таро: {e}")

        # Если карт нет, запускаем скрипт для их добавления
        if not cards_exist:
            logger.warning("Карты Таро отсутствуют в базе данных")

            try:
                # Пробуем импортировать и запустить функцию добавления карт
                import fix_tarot_cards
                fix_tarot_cards.fix_cards()
                logger.info("Карты Таро успешно добавлены")
            except Exception as e:
                logger.error(f"Ошибка при добавлении карт Таро: {e}")

                # Пробуем добавить хотя бы базовые карты
                try:
                    import add_basic_cards
                    add_basic_cards.add_basic_cards()
                    logger.info("Базовые карты Таро добавлены")
                except Exception as e:
                    logger.error(f"Ошибка при добавлении базовых карт Таро: {e}")
    except Exception as e:
        logger.error(f"Ошибка при инициализации приложения: {e}")

# Инициализируем приложение при запуске
@app.on_event("startup")
async def startup_event():
    await initialize_app()

# Класс для проксирования запросов к другому FastAPI приложению
class ProxyMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        path = request.url.path

        # Если запрос к API мини-приложения или к мини-приложению, не проксируем его
        if path.startswith('/api/tarot/') or path.startswith('/api/user/') or path.startswith('/mini-app/'):
            return await call_next(request)

        # Проксируем остальные запросы к FastAPI
        url = f"{FASTAPI_URL}{path}"

        # Получаем исходные заголовки
        headers = {k: v for k, v in request.headers.items() if k.lower() != 'host'}

        # Получаем метод запроса
        method = request.method

        # Получаем параметры запроса
        params = dict(request.query_params)

        # Получаем тело запроса
        body = await request.body()

        # Проксируем запрос
        try:
            async with httpx.AsyncClient() as client:
                resp = await client.request(
                    method=method,
                    url=url,
                    headers=headers,
                    params=params,
                    content=body,
                    cookies=request.cookies,
                    follow_redirects=False
                )

                # Создаем ответ
                return Response(
                    content=resp.content,
                    status_code=resp.status_code,
                    headers=dict(resp.headers),
                    background=BackgroundTask(resp.aclose)
                )
        except httpx.RequestError as e:
            logger.error(f"Ошибка при проксировании запроса: {e}")
            return JSONResponse(
                content={"error": f"Ошибка при проксировании запроса: {str(e)}"},
                status_code=500
            )

# Добавляем middleware для проксирования запросов
app.add_middleware(ProxyMiddleware)

# Импортируем API для мини-приложения
from tarot_mini_app_api import mini_app_api

# Включаем API мини-приложения в основное приложение
app.include_router(mini_app_api)

# Маршрут для отображения мини-приложения
@app.get('/mini-app/', response_class=HTMLResponse)
@app.get('/mini-app/{path:path}', response_class=HTMLResponse)
async def serve_mini_app(request: Request, path: Optional[str] = None):
    """
    Обслуживание мини-приложения Telegram.
    """
    return templates.TemplateResponse("index.html", {"request": request})

if __name__ == "__main__":
    # Запускаем FastAPI на порту 5000
    import uvicorn
    uvicorn.run("main_compatibility:app", host="0.0.0.0", port=5000, reload=True)
