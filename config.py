"""
Конфигурация приложения
"""
import os
import dotenv

# Загрузка переменных окружения из .env файла
dotenv.load_dotenv()

# Общие настройки
DEBUG = os.environ.get('DEBUG', 'False').lower() in ('true', 't', '1', 'yes', 'y')

# Настройки для Telegram Bot
TELEGRAM_TOKEN = os.environ.get('TELEGRAM_TOKEN')
BOT_TOKEN = TELEGRAM_TOKEN  # Для обратной совместимости
BOT_WEBHOOK_URL = os.environ.get('BOT_WEBHOOK_URL')
USE_WEBHOOK = os.environ.get('USE_WEBHOOK', 'False').lower() in ('true', 't', '1', 'yes', 'y')

# Настройки для AWS и DynamoDB
AWS_REGION = os.environ.get('AWS_REGION', 'eu-north-1')
# Установка переменной окружения AWS_DEFAULT_REGION для boto3
os.environ['AWS_DEFAULT_REGION'] = AWS_REGION

# Add a check to ensure AWS_REGION is set
if not AWS_REGION:
    raise ValueError("AWS_REGION environment variable is not set.")


AWS_ACCESS_KEY_ID = os.environ.get('AWS_ACCESS_KEY_ID')
AWS_SECRET_ACCESS_KEY = os.environ.get('AWS_SECRET_ACCESS_KEY')
ENVIRONMENT = os.environ.get('ENVIRONMENT', 'dev')
DYNAMODB_HOST = os.environ.get('DYNAMODB_HOST')  # Для локальной разработки
TABLE_PREFIX = "Tarot-"  # Стандартизованные имена таблиц

# Настройки для AWS S3
S3_BUCKET_NAME = os.environ.get('S3_BUCKET_NAME', f'valtarobot-images-{ENVIRONMENT}')
USE_S3_FOR_IMAGES = os.environ.get('USE_S3_FOR_IMAGES', 'True').lower() in ('true', 't', '1', 'yes', 'y')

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
