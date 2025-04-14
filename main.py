"""
Точка входа для веб-приложения Tarot Bot.

Для запуска через Gunicorn: gunicorn --bind 0.0.0.0:5000 main:app
"""
import logging
import os
import sys

# Настройка логирования
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", 
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Используем Flask-приложение из main_compatibility.py для совместимости с WSGI
# При запуске веб-приложения через Gunicorn будут использоваться proxy-функции
# для перенаправления запросов к FastAPI на порту 8000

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
        # Используем новый полноценный FastAPI бэкенд
        from fastapi_app import app as fastapi_app
        logger.info("Запуск только FastAPI через uvicorn...")
        port = int(os.environ.get("FASTAPI_PORT", 8001))
        logger.info(f"FastAPI запускается на порту {port}")
        uvicorn.run(fastapi_app, host="0.0.0.0", port=port, log_level="info")
    elif "--admin" in sys.argv or "admin" in sys.argv:
        # Запуск административного интерфейса
        import uvicorn
        from fastapi_app import app as admin_app
        logger.info("Запуск административного интерфейса FastAPI...")
        port = int(os.environ.get("WEB_PORT", 5000))
        logger.info(f"Административный интерфейс запускается на порту {port}")
        uvicorn.run(admin_app, host="0.0.0.0", port=port, log_level="info")
    else:
        # По умолчанию запускаем и бота, и FastAPI в разных потоках
        import threading
        import uvicorn
        # Используем новый полноценный FastAPI бэкенд
        from fastapi_app import app as fastapi_app
        from bot import run_bot
        
        def start_fastapi():
            """Запуск FastAPI в отдельном потоке"""
            logger.info("Запуск FastAPI через uvicorn...")
            port = int(os.environ.get("FASTAPI_PORT", 8001))
            logger.info(f"FastAPI запускается на порту {port}")
            uvicorn.run(fastapi_app, host="0.0.0.0", port=port, log_level="info")
        
        # Запускаем FastAPI в отдельном потоке
        fastapi_thread = threading.Thread(target=start_fastapi)
        fastapi_thread.daemon = True  # Поток завершится, когда завершится основной
        fastapi_thread.start()
        
        # Проверяем наличие лок-файла перед запуском
        import os
        from bot import LOCK_FILE
        
        # Удаляем старый лок-файл, если он существует
        if os.path.exists(LOCK_FILE):
            try:
                os.remove(LOCK_FILE)
                logger.info(f"Удален старый лок-файл: {LOCK_FILE}")
            except Exception as e:
                logger.error(f"Ошибка при удалении старого лок-файла: {e}")
        
        # Запускаем бота в основном потоке без принудительного флага
        logger.info("Запуск Telegram-бота в основном потоке...")
        run_bot(force=False)