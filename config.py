"""
Модуль конфигурации для приложения.
Содержит настройки для различных компонентов.
"""
import os
import dotenv

# Загрузка переменных окружения из .env файла
dotenv.load_dotenv()

# Общие настройки
DEBUG = os.environ.get('DEBUG', 'False').lower() in ('true', 't', '1', 'yes', 'y')

# Настройки для Telegram Bot
TELEGRAM_BOT_TOKEN = os.environ.get('TELEGRAM_BOT_TOKEN')
BOT_TOKEN = TELEGRAM_BOT_TOKEN  # Для обратной совместимости
BOT_WEBHOOK_URL = os.environ.get('BOT_WEBHOOK_URL')
USE_WEBHOOK = os.environ.get('USE_WEBHOOK', 'False').lower() in ('true', 't', '1', 'yes', 'y')

# Настройки для AWS и DynamoDB
AWS_REGION = os.environ.get('APP_REGION', os.environ.get('AWS_REGION', 'eu-north-1'))
AWS_ACCESS_KEY_ID = os.environ.get('AWS_ACCESS_KEY_ID')
AWS_SECRET_ACCESS_KEY = os.environ.get('AWS_SECRET_ACCESS_KEY')
ENVIRONMENT = os.environ.get('ENVIRONMENT', 'dev')
DYNAMODB_HOST = os.environ.get('DYNAMODB_HOST')  # Для локальной разработки
TABLE_PREFIX = "TarotBot-"  # Стандартизованные имена таблиц

# Настройки для OpenAI
OPENAI_API_KEY = os.environ.get('OPENAI_API_KEY')

# Пути к файлам
TAROT_CARDS_FILE = 'tarot_cards.json'
DEFAULT_BOT_TEXTS_FILE = 'default_bot_texts.json'

# Настройки веб-интерфейса
WEB_HOST = os.environ.get('WEB_HOST', '0.0.0.0')
WEB_PORT = int(os.environ.get('WEB_PORT', 5000))
FASTAPI_PORT = int(os.environ.get('FASTAPI_PORT', 8000))

def get_db_config():
    """
    Возвращает конфигурацию для базы данных DynamoDB.
    
    Returns:
        dict: Словарь с настройками для DynamoDB
    """
    return {
        'type': 'dynamodb',
        'region': AWS_REGION,
        'host': DYNAMODB_HOST,
        'prefix': TABLE_PREFIX,
        'environment': ENVIRONMENT
    }