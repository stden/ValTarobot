"""
Точка входа для веб-приложения Tarot Bot.

Для запуска через Gunicorn: gunicorn --bind 0.0.0.0:5000 main:app
"""
import os
import sys
import logging
from asgiref.wsgi import WsgiToAsgi
from main_web import app as fastapi_app

# Настройка логирования
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", 
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Адаптер из ASGI в WSGI для совместимости с обычным Gunicorn
# FastAPI - это ASGI фреймворк, но Gunicorn по умолчанию ожидает WSGI
class ASGIMiddleware:
    def __init__(self, asgi_app):
        self.asgi_app = asgi_app

    def __call__(self, environ, start_response):
        # Преобразуем WSGI-вызов в ASGI через адаптер
        return WsgiToAsgi(self.asgi_app)(environ, start_response)

# Создаем обертку для совместимости с Gunicorn
app = ASGIMiddleware(fastapi_app)

if __name__ == "__main__":
    # Проверяем аргументы командной строки
    if "--bot-only" in sys.argv or "bot-only" in sys.argv:
        # Если передан аргумент --bot-only, запускаем только Telegram-бота
        from bot import run_bot
        logger.info("Запуск только Telegram-бота...")
        run_bot()
    elif "--web-only" in sys.argv or "web-only" in sys.argv:
        # Если передан аргумент --web-only, запускаем только FastAPI
        import uvicorn
        logger.info("Запуск только FastAPI через uvicorn...")
        port = int(os.environ.get("PORT", 8000))
        uvicorn.run(fastapi_app, host="0.0.0.0", port=port, log_level="info")
    else:
        # По умолчанию запускаем и бота, и FastAPI в разных потоках
        import threading
        import uvicorn
        from bot import run_bot
        
        def start_fastapi():
            """Запуск FastAPI в отдельном потоке"""
            logger.info("Запуск FastAPI через uvicorn...")
            port = int(os.environ.get("PORT", 8000))
            uvicorn.run(fastapi_app, host="0.0.0.0", port=port, log_level="info")
        
        # Запускаем FastAPI в отдельном потоке
        fastapi_thread = threading.Thread(target=start_fastapi)
        fastapi_thread.daemon = True  # Поток завершится, когда завершится основной
        fastapi_thread.start()
        
        # Запускаем бота в основном потоке
        logger.info("Запуск Telegram-бота в основном потоке...")
        run_bot()