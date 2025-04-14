"""
AWS Lambda handler для Telegram бота.
Принимает webhook-запросы от Telegram API и обрабатывает их.
"""

import os
import json
import logging
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes, CallbackQueryHandler
from bot import initialize_database, set_bot_commands
from config import BOT_TOKEN

# Настройка логирования для Lambda
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)
logger = logging.getLogger(__name__)

def create_application():
    """
    Создает и настраивает экземпляр Application для обработки обновлений.
    """
    logger.info("Initializing application for webhook...")
    
    # Инициализируем базу данных
    initialize_database()
    
    # Создаем экземпляр Application
    application = Application.builder().token(BOT_TOKEN).build()
    
    # Регистрируем обработчики
    from dynamo_handlers import get_handlers
    
    for handler in get_handlers():
        application.add_handler(handler)
        logger.info(f"Added handler: {type(handler).__name__}")
    
    # Регистрируем обработчик ошибок
    async def error_handler(update, context: ContextTypes.DEFAULT_TYPE):
        logger.error(f"Exception while handling an update: {context.error}")
        if update:
            user_info = f"User ID: {update.effective_user.id}" if update.effective_user else "Unknown user"
            logger.error(f"Update: {update.update_id} - {user_info}")
    
    application.add_error_handler(error_handler)
    
    # Устанавливаем команды бота через API
    set_bot_commands(application)
    
    return application

# Создаем экземпляр Application при запуске модуля
# Это выполняется один раз при "холодном старте" Lambda
application = create_application()

def lambda_handler(event, context):
    """
    AWS Lambda handler для обработки webhook-запросов от Telegram.
    
    Args:
        event (dict): Событие AWS Lambda с данными запроса
        context (LambdaContext): Контекст выполнения Lambda
        
    Returns:
        dict: Ответ для API Gateway
    """
    logger.info("Received webhook request")
    
    try:
        # Извлекаем тело запроса из события API Gateway
        if 'body' in event:
            body = event['body']
            
            # Если тело закодировано в base64, декодируем его
            if event.get('isBase64Encoded', False):
                import base64
                body = base64.b64decode(body).decode('utf-8')
                
            # Преобразуем JSON в словарь Python
            if isinstance(body, str):
                update_data = json.loads(body)
            else:
                update_data = body
        else:
            # В случае тестирования через AWS Lambda Console
            logger.warning("No body in event, using event as update_data (might be a test)")
            update_data = event
        
        # Создаем объект Update из данных
        update = Update.de_json(update_data, application.bot)
        
        # Предоставляем обновление в Application для обработки
        application.process_update(update)
        
        # Возвращаем успешный ответ
        return {
            'statusCode': 200,
            'headers': {'Content-Type': 'application/json'},
            'body': json.dumps({'status': 'ok'})
        }
    except Exception as e:
        logger.error(f"Error processing update: {e}", exc_info=True)
        # Возвращаем ошибку сервера
        return {
            'statusCode': 500,
            'headers': {'Content-Type': 'application/json'},
            'body': json.dumps({'status': 'error', 'message': str(e)})
        }

if __name__ == "__main__":
    # Для локального тестирования Lambda handler
    sample_event = {
        'body': json.dumps({
            'update_id': 12345,
            'message': {
                'message_id': 1,
                'date': 1617550400,
                'chat': {
                    'id': 123456789,
                    'type': 'private',
                    'first_name': 'Test',
                    'username': 'test_user'
                },
                'text': '/start',
                'entities': [
                    {
                        'type': 'bot_command',
                        'offset': 0,
                        'length': 6
                    }
                ]
            }
        })
    }
    
    result = lambda_handler(sample_event, None)
    print(f"Lambda handler response: {result}")