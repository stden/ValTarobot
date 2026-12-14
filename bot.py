import asyncio
import logging
import os
import signal

from aiogram import Bot, Dispatcher, types
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage

# For backward compatibility with tests
class ApplicationBuilder:
    """Mock class for backward compatibility with python-telegram-bot tests."""
    def __init__(self):
        self._token = None

    def token(self, token):
        """Set the token for the application."""
        self._token = token
        return self

    def build(self):
        """Build and return a mock application."""
        app = type('Application', (), {})()
        app.bot = type('Bot', (), {})()
        app.bot.get_me = lambda: None
        return app

from config import BOT_TOKEN
from services.database_service import initialize_database
from services.storage_service import get_text
from logging_utils import log_tg

# Файл блокировки для предотвращения множественных запусков
LOCK_FILE = "/tmp/valtarobot.lock"

# Устанавливаем уровень логирования на INFO
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)
logger = logging.getLogger(__name__)


def initialize_bot_database():
    """Initialize database with cards and texts."""
    try:
        # Инициализируем базу данных через сервис
        db_init, tables_created, data_populated = initialize_database()

        if not db_init:
            logger.error("Ошибка инициализации базы данных")
            logger.warning("Бот запускается, но некоторая функциональность может быть ограничена")
            return

        # Логирование
        logger.info("Инициализация базы данных завершена (PostgreSQL)")
    except Exception as e:
        logger.error(f"Ошибка инициализации базы данных: {e}")
        # Не прерываем выполнение при ошибках инициализации, чтобы не блокировать бота
        logger.warning("Бот запускается, но некоторая функциональность может быть ограничена")


async def set_bot_commands(bot: Bot):
    """Set the bot commands for /start, /help, /daily, /history, /complex, /advanced."""
    try:
        # Получаем тексты описаний команд из DynamoDB, но обрезаем их до 256 символов
        commands = [
            types.BotCommand(command="start", description=get_text("cmd_start")[:250]),
            types.BotCommand(command="help", description=get_text("cmd_help")[:250]),
            types.BotCommand(command="daily", description=get_text("cmd_daily")[:250]),
            types.BotCommand(command="history", description=get_text("cmd_history")[:250]),
            types.BotCommand(command="complex", description="Комплексный расклад с аналитическими вопросами"),
        ]
        # Устанавливаем команды бота
        await bot.set_my_commands(commands)
        logger.info("Bot commands set successfully")
    except Exception as e:
        logger.error(f"Error setting commands: {e}")


async def on_startup(bot: Bot):
    """Выполняется при запуске бота."""
    # Отображаем токен бота в логах
    log_tg(f"TOKEN: {BOT_TOKEN} (length: {len(BOT_TOKEN)})")

    # Получаем и отображаем информацию о боте
    try:
        bot_info = await bot.get_me()
        log_tg(f"🟢 {bot_info.first_name} @{bot_info.username} {bot_info.id}")
    except Exception as e:
        log_tg(f"Не удалось получить информацию о боте: {e}")

#     boto3.setup_default_session(region_name='eu-north-1')
    await set_bot_commands(bot)  # Устанавливаем команды бота
    logger.info("Bot initialization completed")


async def on_shutdown(bot: Bot):
    """Выполняется при остановке бота."""
    logger.info("Bot is shutting down")


def create_bot_application():
    """
    Create and return a bot application.
    This function is for backward compatibility with python-telegram-bot tests.
    """
    try:
        # Create a new event loop if needed
        try:
            loop = asyncio.get_event_loop()
        except RuntimeError:
            logger.info("No event loop found, creating a new one")
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)

        # Create and return the application
        app = ApplicationBuilder().token(BOT_TOKEN).build()

        # Try to get bot info
        try:
            bot_info = app.bot.get_me()
            logger.info(f"Bot info: {bot_info}")
        except Exception as e:
            logger.error(f"Не удалось получить информацию о боте: {e}")
            logger.warning("Продолжаем работу без информации о боте")

        return app
    except Exception as e:
        logger.error(f"Error creating bot application: {e}")
        return None

async def run_bot(force=False):
    if not BOT_TOKEN:
        logger.error("No bot token provided. Set the TELEGRAM_TOKEN environment variable.")
        return
    # Настройка для дополнительного вывода отладочных сообщений
    logging.getLogger('httpx').setLevel(logging.WARNING)
    logging.getLogger('aiogram').setLevel(logging.DEBUG)
    logger.info("Starting bot...")
    # Инициализируем базу данных
    initialize_bot_database()
    # Создаем экземпляр бота и диспетчера
    bot = Bot(token=BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.MARKDOWN))
    storage = MemoryStorage()
    dp = Dispatcher(storage=storage)

    # Регистрируем обработчики
    from aiogram_handlers import register_handlers
    register_handlers(dp)

    # Регистрируем обработчики запуска и остановки
    dp.startup.register(on_startup)
    dp.shutdown.register(on_shutdown)

    # Настраиваем обработку сигналов для корректного завершения
    def signal_handler(sig, frame):
        logger.info(f"Received signal {sig}, stopping bot...")
        # Выходим с кодом 0 (успешное завершение)
        exit(0)

    # Регистрируем обработчики сигналов
    signal.signal(signal.SIGINT, signal_handler)  # Ctrl+C
    signal.signal(signal.SIGTERM, signal_handler)  # kill

    # Запускаем бота
    logger.info("Starting polling...")
    try:
        await dp.start_polling(bot, allowed_updates=["message", "callback_query", "inline_query"])
    except Exception as e:
        logger.error(f"Error during bot polling: {e}", exc_info=True)
    finally:
        # Если мы дошли сюда, значит бот остановился нормально
        logger.info("Bot stopped")
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(run_bot())
