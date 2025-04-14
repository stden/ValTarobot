import logging
from bot import run_bot

# Настройка логирования
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Сюда подключится gunicorn при запуске веб-сервера
from wsgi_app import app

# Функция запуска бота
def start_bot():
    """Запуск Telegram бота."""
    logger.info("Starting Tarot Reading Bot...")
    run_bot()

# Точка входа для запуска скрипта напрямую
if __name__ == "__main__":
    start_bot()
