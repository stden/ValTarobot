#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
AWS Lambda handler для Telegram бота с использованием python-telegram-bot v20.0.
Исправленная версия для работы с переменной окружения APP_REGION вместо AWS_REGION.
"""

import os
import json
import logging
import boto3
import telegram
from telegram.ext import (
    Application, CommandHandler, MessageHandler, CallbackQueryHandler,
    ConversationHandler, filters
)

from dynamo_handlers import (
    start, help_command, daily_card, handle_text_message, help_daily_command,
    handle_callback, get_user_history, start_custom_reading, check_database,
    WAITING_FOR_READING_TYPE, WAITING_FOR_QUESTION
)
from complex_reading_handler import (
    start_complex_reading, process_situation, button_handler,
    process_question_refinement, cancel, SITUATION, CHOOSE_QUESTIONS,
    REFINE_QUESTIONS, DRAW_CARDS, SHOW_RESULT
)
from config import get_db_config

# Инициализация логирования
logger = logging.getLogger()
logger.setLevel(logging.INFO)

# Получаем токен из переменных окружения
TELEGRAM_TOKEN = os.environ.get('TELEGRAM_BOT_TOKEN')
if not TELEGRAM_TOKEN:
    raise ValueError("Не указан токен TELEGRAM_BOT_TOKEN")

# Инициализация бота и приложения
bot = telegram.Bot(token=TELEGRAM_TOKEN)

# Флаги для проверки окружения
USE_WEBHOOK = os.environ.get('USE_WEBHOOK', 'False').lower() == 'true'
USE_DYNAMODB = os.environ.get('USE_DYNAMODB', 'False').lower() == 'true'
APP_REGION = os.environ.get('APP_REGION', 'eu-central-1')

def initialize_database():
    """Initialize database with cards and texts."""
    from dynamo_models import create_tables
    from dynamo_tarot_data import initialize_cards
    from dynamo_bot_texts import initialize_bot_texts
    
    # Конфигурация DynamoDB
    if USE_DYNAMODB:
        dynamodb_config = get_db_config()
        dynamodb_config['region'] = APP_REGION  # Используем APP_REGION вместо AWS_REGION
        
        # Создаем таблицы (если они не существуют)
        tables_created = create_tables(dynamodb_config)
        logger.info(f"Создано таблиц: {tables_created}")
        
        # Инициализируем карты Таро и тексты бота
        initialize_cards()
        initialize_bot_texts()
        
        logger.info("Инициализация базы данных завершена (DynamoDB)")
    else:
        logger.warning("DynamoDB отключен, данные будут загружены по умолчанию!")

def create_application():
    """Create and configure the application."""
    # Инициализация базы данных
    initialize_database()
    
    # Настройка обработчика ошибок
    async def error_handler(update, context):
        """Логирует ошибки, вызванные обновлениями."""
        logger.error(f"Исключение при обработке обновления: {context.error}")
    
    # Создание приложения
    application = Application.builder().token(TELEGRAM_TOKEN).build()
    
    # Инициализация обработчиков команд и сообщений
    logger.info("Registering handlers...")
    
    # Обработчик для обычного расклада
    conv_handler = ConversationHandler(
        entry_points=[CommandHandler("custom", start_custom_reading)],
        states={
            WAITING_FOR_READING_TYPE: [
                CallbackQueryHandler(start_custom_reading, pattern="^(single|three|celtic)$")
            ],
            WAITING_FOR_QUESTION: [MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text_message)]
        },
        fallbacks=[CommandHandler("cancel", cancel)],
        per_message=False,
    )
    
    # Обработчик для комплексного расклада
    complex_reading_handler = ConversationHandler(
        entry_points=[CommandHandler("complex", start_complex_reading)],
        states={
            SITUATION: [MessageHandler(filters.TEXT & ~filters.COMMAND, process_situation)],
            CHOOSE_QUESTIONS: [CallbackQueryHandler(button_handler)],
            REFINE_QUESTIONS: [MessageHandler(filters.TEXT & ~filters.COMMAND, process_question_refinement)],
            DRAW_CARDS: [CallbackQueryHandler(button_handler)],
            SHOW_RESULT: [CallbackQueryHandler(button_handler)]
        },
        fallbacks=[CommandHandler("cancel", cancel)],
        per_message=False,
    )
    
    # Добавление обработчиков в приложение
    application.add_handler(conv_handler)
    application.add_handler(complex_reading_handler)
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CommandHandler("daily", daily_card))
    application.add_handler(CommandHandler("history", get_user_history))
    application.add_handler(CallbackQueryHandler(handle_callback))
    
    # Добавление обработчика ошибок
    application.add_error_handler(error_handler)
    
    return application

def process_telegram_update(update_data):
    """Process a Telegram update via webhook."""
    logger.info("Получено обновление через webhook")
    
    try:
        # Преобразуем строку JSON в словарь
        if isinstance(update_data, str):
            update_data = json.loads(update_data)
        
        # Получаем объект Update
        update = telegram.Update.de_json(update_data, bot)
        
        # Обрабатываем обновление асинхронно
        application = create_application()
        application.process_update(update)
        
        return {
            'statusCode': 200,
            'body': json.dumps({'status': 'success'})
        }
    except Exception as e:
        logger.error(f"Ошибка при обработке обновления: {str(e)}")
        return {
            'statusCode': 500,
            'body': json.dumps({'status': 'error', 'message': str(e)})
        }

def lambda_handler(event, context):
    """
    AWS Lambda handler function.
    
    Args:
        event: AWS Lambda event
        context: AWS Lambda context
        
    Returns:
        dict: Response with status code and body
    """
    logger.info("Получено событие Lambda: " + json.dumps(event))
    
    # Проверка подключения к базе данных
    check_database()
    
    # Обработка вызова Lambda через API Gateway
    if 'body' in event:
        try:
            # API Gateway может отправлять тело как строку JSON
            body = event['body']
            
            if isinstance(body, str):
                update_data = json.loads(body)
            else:
                update_data = body
                
            # Проверяем, что это обновление от Telegram
            if 'update_id' in update_data:
                return process_telegram_update(update_data)
            else:
                logger.error("Неверный формат обновления Telegram")
                return {
                    'statusCode': 400,
                    'body': json.dumps({'status': 'error', 'message': 'Invalid Telegram update format'})
                }
        except Exception as e:
            logger.error(f"Ошибка при обработке запроса: {str(e)}")
            return {
                'statusCode': 500,
                'body': json.dumps({'status': 'error', 'message': str(e)})
            }
    
    # Вызов напрямую (не через API Gateway)
    return {
        'statusCode': 200,
        'body': json.dumps({'status': 'success', 'message': 'Lambda function executed successfully'})
    }