import logging
import os
from telegram.ext import ApplicationBuilder, Application
from config import BOT_TOKEN
from dynamo_models import init_dynamodb
from db import DynamoDBManager
from dynamo_tarot_data import initialize_cards
from dynamo_bot_texts import populate_bot_texts, get_text

# Устанавливаем уровень логирования на INFO для Lambda
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Путь к лок-файлу для предотвращения множественных запусков бота
# В Lambda это не используется, но сохраняем для совместимости
LOCK_FILE = "tarot_bot.lock"

def initialize_database():
    """Initialize database with cards and texts."""
    try:
        # Инициализируем DynamoDB через централизованный менеджер
        DynamoDBManager.init_db()
        
        # Создаем таблицы, если они не существуют
        tables_created = DynamoDBManager.create_tables()
        
        # Загружаем первоначальные данные, если созданы новые таблицы
        if tables_created > 0:
            DynamoDBManager.populate_default_data()

        # Загружаем карты Таро
        cards_ready = initialize_cards()
        if not cards_ready:
            logger.warning("Карты Таро не загружены в базу данных. Запустите скрипт fix_tarot_cards.py для загрузки")

            # Автоматически запускаем скрипт fix_tarot_cards.py, если он существует
            import os
            if os.path.exists("fix_tarot_cards.py"):
                try:
                    import importlib.util
                    spec = importlib.util.spec_from_file_location("fix_tarot_cards", "fix_tarot_cards.py")
                    if spec:
                        fix_tarot_cards = importlib.util.module_from_spec(spec)
                        spec.loader.exec_module(fix_tarot_cards)
                        logger.info("Запуск автоматического исправления карт...")
                        fix_tarot_cards.fix_cards()
                        logger.info("Автоматическое исправление карт завершено")
                except Exception as fix_err:
                    logger.error(f"Ошибка автоматического исправления карт: {fix_err}")

        # Загружаем тексты бота
        populate_bot_texts()

        # Логирование
        logger.info("Инициализация базы данных завершена (DynamoDB)")
    except Exception as e:
        logger.error(f"Ошибка инициализации базы данных: {e}")
        # Не прерываем выполнение при ошибках инициализации, чтобы не блокировать бота
        logger.warning("Бот запускается, но некоторая функциональность может быть ограничена")

def create_bot_application() -> Application:
    """Create and configure the bot application."""
    # В Lambda не инициализируем базу данных здесь - это делается отдельно
    # Чтобы сохранить совместимость с локальной версией, проверяем наличие переменной
    if not os.environ.get('AWS_LAMBDA_FUNCTION_NAME'):
        # Если не в среде Lambda, то инициализируем базу данных
        initialize_database()

    # Отображаем токен бота в логах
    logger.info(f"Bot TOKEN: {BOT_TOKEN[:5]}...{BOT_TOKEN[-5:]} (length: {len(BOT_TOKEN)})")

    # Создаем приложение с разными настройками в зависимости от среды
    builder = ApplicationBuilder().token(BOT_TOKEN)

    # В Lambda используем другой транспорт
    if os.environ.get('AWS_LAMBDA_FUNCTION_NAME'):
        # Для Lambda используем приложение без веб-хуков (они обрабатываются отдельно)
        builder = builder.concurrent_updates(False)

    application = builder.build()

    # Получаем и отображаем информацию о боте
    try:
        import asyncio
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        bot_info = loop.run_until_complete(application.bot.get_me())
        logger.info(f"Bot Name: {bot_info.first_name}")
        logger.info(f"Bot Username: @{bot_info.username}")
        logger.info(f"Bot ID: {bot_info.id}")
    except Exception as e:
        logger.error(f"Не удалось получить информацию о боте: {e}")
        logger.warning("Продолжаем работу, но некоторые функции могут быть недоступны")

    # Add error handler to log exceptions
    async def error_handler(update, context):
        logger.error(f"Exception while handling an update: {context.error}")
        import traceback
        traceback.print_exc()

    application.add_error_handler(error_handler)

    # Set AWS region for boto3 clients
    import boto3
    boto3.setup_default_session(region_name='eu-north-1')

    # Register handlers
    logger.info("Registering handlers...")

    # Используем обработчики для DynamoDB
    from dynamo_handlers import get_handlers

    for handler in get_handlers():
        application.add_handler(handler)
        logger.info(f"Added handler: {type(handler).__name__}")

    return application

def set_bot_commands(application):
    """Set the bot commands for /start, /help, /daily, /history, /complex, /advanced."""
    import threading
    import requests

    # Использовать HTTP API Telegram напрямую с текстами из базы данных
    def set_commands_via_api():
        try:
            # Получаем тексты описаний команд из DynamoDB, но обрезаем их до 256 символов
            # Более короткие описания для команд бота (максимум 256 символов)
            commands = [
                {"command": "start", "description": get_text("cmd_start")[:250]},
                {"command": "help", "description": get_text("cmd_help")[:250]},
                {"command": "daily", "description": get_text("cmd_daily")[:250]},
                {"command": "history", "description": get_text("cmd_history")[:250]},
                {"command": "complex", "description": "Комплексный расклад с аналитическими вопросами"},
                {"command": "advanced", "description": "Продвинутые расклады (Три карты, Кельтский крест)"}
            ]

            # Отправляем запрос к API для установки команд с таймаутом
            url = f"https://api.telegram.org/bot{BOT_TOKEN}/setMyCommands"
            response = requests.post(url, json={"commands": commands}, timeout=10)  # Добавляем таймаут 10 секунд
            if response.status_code == 200 and response.json().get("ok"):
                logger.info("Bot commands set successfully via API")
            else:
                logger.error(f"Failed to set commands via API: {response.text}")
        except Exception as e:
            logger.error(f"Error setting commands via API: {e}")

    # Запускаем установку команд в отдельном потоке, чтобы не блокировать основной поток
    threading.Thread(target=set_commands_via_api).start()

def run_bot(force=False):
    """
    Run the bot.

    Args:
        force (bool): Если True, игнорирует проверку на другие запущенные экземпляры
                     и запускает бота в любом случае.
    """
    if not BOT_TOKEN:
        logger.error("No bot token provided. Set the TELEGRAM_TOKEN environment variable.")
        return

    import time

    if os.path.exists(LOCK_FILE) and not force:
        # Проверяем, актуален ли лок-файл (не старше 60 секунд)
        file_age = time.time() - os.path.getmtime(LOCK_FILE)
        if file_age < 60:
            logger.warning(f"Bot instance is already running (lock file age: {file_age:.1f}s). Use force=True to override.")
            return
        else:
            logger.info(f"Found stale lock file (age: {file_age:.1f}s), removing and continuing.")
            try:
                os.remove(LOCK_FILE)
            except Exception as e:
                logger.error(f"Error removing stale lock file: {e}")

    # Создаем лок-файл
    try:
        with open(LOCK_FILE, "w") as f:
            f.write(str(time.time()))
    except Exception as e:
        logger.error(f"Error creating lock file: {e}")
        # Продолжаем выполнение, даже если не удалось создать лок-файл

    # Настройка для дополнительного вывода отладочных сообщений
    logging.getLogger('httpx').setLevel(logging.WARNING)
    logging.getLogger('telegram').setLevel(logging.DEBUG)
    logging.getLogger('telegram.ext').setLevel(logging.DEBUG)

    logger.info("Starting bot...")

    # Создаем и запускаем бота
    application = create_bot_application()

    # Сначала инициализируем бота
    logger.info("Bot initialization completed")

    # Устанавливаем команды бота
    try:
        # Устанавливаем команды бота
        set_bot_commands(application)
    except Exception as e:
        logger.error(f"Error during bot initialization: {e}", exc_info=True)

    # Настраиваем обработку сигналов для корректного завершения
    import atexit
    import signal

    def cleanup_lock_file():
        """Удаляет лок-файл при остановке бота."""
        try:
            if os.path.exists(LOCK_FILE):
                os.remove(LOCK_FILE)
                logger.info(f"Lock file removed: {LOCK_FILE}")
        except Exception as e:
            logger.error(f"Error removing lock file: {e}")

    # Регистрируем функцию очистки при выходе
    atexit.register(cleanup_lock_file)

    # Обрабатываем сигналы завершения
    def signal_handler(sig, frame):
        logger.info(f"Received signal {sig}, stopping bot...")
        cleanup_lock_file()
        # Выходим с кодом 0 (успешное завершение)
        exit(0)

    # Регистрируем обработчики сигналов
    signal.signal(signal.SIGINT, signal_handler)  # Ctrl+C
    signal.signal(signal.SIGTERM, signal_handler)  # kill

    logger.info("Starting polling...")
    try:
        # Создаем новый event loop для asyncio
        import asyncio
        # Проверяем, есть ли цикл событий
        try:
            loop = asyncio.get_event_loop()
        except RuntimeError:
            # Если нет цикла событий, создаем новый
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)

        # Запускаем бота
        application.run_polling(drop_pending_updates=True, allowed_updates=["message", "callback_query", "inline_query"])
    except Exception as e:
        logger.error(f"Error during bot polling: {e}", exc_info=True)
    finally:
        # Если мы дошли сюда, значит бот остановился нормально
        logger.info("Bot stopped")
        cleanup_lock_file()
