import logging
from telegram.ext import ApplicationBuilder, Application
from handlers import get_handlers
from db import init_db
from config import BOT_TOKEN
import tarot_data
import bot_texts
from db import get_db_session

# Устанавливаем уровень логирования на DEBUG
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.DEBUG
)
logger = logging.getLogger(__name__)

def initialize_database():
    """Initialize database with cards and texts."""
    # Initialize database
    init_db()
    
    # Populate database with tarot cards and bot texts
    with get_db_session() as session:
        tarot_data.populate_cards(session)
        bot_texts.populate_bot_texts(session)
        
        # Получаем текст из базы данных для логирования
        from bot_texts import get_text
        logger.info(get_text(session, "bot_initialized"))

def create_bot_application() -> Application:
    """Create and configure the bot application."""
    # Сначала инициализируем базу данных
    initialize_database()
    
    # Create application with more detailed logging
    application = ApplicationBuilder().token(BOT_TOKEN).build()
    
    # Add error handler to log exceptions
    async def error_handler(update, context):
        logger.error(f"Exception while handling an update: {context.error}")
        import traceback
        traceback.print_exc()
    
    application.add_error_handler(error_handler)
    
    # Register handlers
    logger.debug("Registering handlers...")
    for handler in get_handlers():
        application.add_handler(handler)
        logger.debug(f"Added handler: {type(handler).__name__}")
    
    return application

def set_bot_commands(application):
    """Set the bot commands for /start, /help, /daily, /history."""
    import threading
    import requests
    from db import get_db_session
    from bot_texts import get_text
    
    # Использовать HTTP API Telegram напрямую с текстами из базы данных
    def set_commands_via_api():
        with get_db_session() as session:
            try:
                # Получаем тексты описаний команд из БД
                commands = [
                    {"command": "start", "description": get_text(session, "cmd_start")},
                    {"command": "help", "description": get_text(session, "cmd_help")},
                    {"command": "daily", "description": get_text(session, "cmd_daily")},
                    {"command": "history", "description": get_text(session, "cmd_history")}
                ]
                
                url = f"https://api.telegram.org/bot{BOT_TOKEN}/setMyCommands"
                response = requests.post(url, json={"commands": commands})
                if response.status_code == 200 and response.json().get("ok"):
                    logger.info("Bot commands set successfully via API")
                else:
                    logger.error(f"Failed to set commands via API: {response.text}")
            except Exception as e:
                logger.error(f"Error setting commands via API: {e}")
    
    # Запускаем установку команд в отдельном потоке, чтобы не блокировать основной поток
    threading.Thread(target=set_commands_via_api).start()

def run_bot():
    """Run the bot."""
    if not BOT_TOKEN:
        logger.error("No bot token provided. Set the TELEGRAM_BOT_TOKEN environment variable.")
        return
    
    # Настройка для дополнительного вывода отладочных сообщений
    logging.getLogger('httpx').setLevel(logging.WARNING)
    logging.getLogger('telegram').setLevel(logging.DEBUG)
    logging.getLogger('telegram.ext').setLevel(logging.DEBUG)
    
    logger.info(f"Starting bot with token: {BOT_TOKEN[:5]}...{BOT_TOKEN[-5:]} (length: {len(BOT_TOKEN)})")
    
    # Создаем и запускаем бота
    application = create_bot_application()
    
    # Выводим информацию о боте для проверки
    try:
        logger.info("Getting bot information...")
        # Просто логируем, что бот инициализирован
        logger.info(f"Bot initialized: {application.bot.username}")
        
        # Устанавливаем команды бота
        set_bot_commands(application)
    except Exception as e:
        logger.error(f"Error during bot initialization: {e}", exc_info=True)
    
    logger.info("Starting polling...")
    application.run_polling(drop_pending_updates=True, allowed_updates=["message", "callback_query", "inline_query"])
    
    logger.info("Bot stopped")
