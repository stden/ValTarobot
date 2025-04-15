"""
AWS Lambda handler для Telegram бота.
Модифицированная версия, использующая APP_REGION вместо AWS_REGION.
"""
import json
import logging
import os
import boto3
from telegram import Update
from telegram.ext import Application, ContextTypes
import dynamo_models
from bot import initialize_database, create_bot_application

# Настройка логирования
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Глобальная переменная для приложения бота
BOT_APP = None

# Устанавливаем правильный регион для AWS
if 'APP_REGION' in os.environ:
    os.environ['AWS_REGION'] = os.environ['APP_REGION']
    logger.info(f"Используем регион из APP_REGION: {os.environ['APP_REGION']}")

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

def setup_bot():
    """Инициализирует базу данных и создает приложение бота."""
    global BOT_APP
    if BOT_APP is None:
        # Инициализация базы данных
        initialize_database()
        
        # Создание приложения бота
        BOT_APP = create_bot_application()
        
        logger.info("Bot application initialized")
    return BOT_APP

async def process_update(update_data):
    """Обрабатывает обновление от Telegram."""
    app = setup_bot()
    
    try:
        # Преобразуем данные в объект Update
        update = Update.de_json(update_data, app.bot)
        
        # Обработка обновления асинхронно
        await app.process_update(update)
        
        logger.info("Update processed successfully")
        return True
    except Exception as e:
        logger.error(f"Error processing update: {e}")
        return False

def lambda_handler(event, context):
    """
    AWS Lambda handler.
    
    Args:
        event: Событие Lambda
        context: Контекст Lambda
        
    Returns:
        dict: Ответ Lambda
    """
    logger.info("Lambda function invoked")
    
    # Проверяем, содержит ли событие тело
    if not event.get('body'):
        logger.warning("No body in event")
        return {
            'statusCode': 400,
            'body': json.dumps({'error': 'No body in request'})
        }
    
    # Получаем тело запроса
    try:
        if isinstance(event['body'], str):
            body = json.loads(event['body'])
        else:
            body = event['body']
    except Exception as e:
        logger.error(f"Error parsing request body: {e}")
        return {
            'statusCode': 400,
            'body': json.dumps({'error': 'Invalid JSON in request body'})
        }
    
    # Обрабатываем обновление от Telegram
    import asyncio
    loop = asyncio.get_event_loop()
    success = loop.run_until_complete(process_update(body))
    
    if success:
        return {
            'statusCode': 200,
            'body': json.dumps({'status': 'success'})
        }
    else:
        return {
            'statusCode': 500,
            'body': json.dumps({'error': 'Error processing update'})
        }