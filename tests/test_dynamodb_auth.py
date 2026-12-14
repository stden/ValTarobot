#!/usr/bin/env python3
"""
Скрипт для тестирования авторизации DynamoDB после рефакторинга.
"""

import os
import sys
import logging
from dotenv import load_dotenv

# Добавляем корневую директорию в путь поиска
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Загружаем переменные окружения
load_dotenv()

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def test_dynamodb_connection():
    """Тестирует подключение к DynamoDB через новый менеджер."""
    logger.info("Тестирование подключения к DynamoDB...")
    
    try:
        # Импортируем после установки переменных окружения
        from db import DynamoDBManager
        from dynamo_models import CardModel, UserModel, ReadingModel, BotTextModel
        
        # Инициализируем DynamoDB
        DynamoDBManager.init_db()
        
        # Пробуем создать таблицы
        tables_created = DynamoDBManager.create_tables()
        logger.info(f"Создано таблиц: {tables_created}")
        
        # Проверяем существование таблиц
        models = [CardModel, UserModel, ReadingModel, BotTextModel]
        for model in models:
            exists = model.exists()
            logger.info(f"Таблица {model.Meta.table_name} {'существует' if exists else 'не существует'}")
        
        logger.info("Тест подключения успешно завершен!")
        return True
        
    except Exception as e:
        logger.error(f"Ошибка при тестировании подключения: {str(e)}")
        return False

def main():
    """Основная функция."""
    logger.info("Начало тестирования DynamoDB авторизации...")
    
    # Проверяем наличие учетных данных
    access_key = os.getenv('AWS_ACCESS_KEY_ID')
    secret_key = os.getenv('AWS_SECRET_ACCESS_KEY')
    region = os.getenv('AWS_REGION', 'eu-north-1')
    
    logger.info(f"AWS_ACCESS_KEY_ID: {'*' * 10}{access_key[-5:] if access_key else 'не установлен'}")
    logger.info(f"AWS_SECRET_ACCESS_KEY: {'*' * 10}{secret_key[-5:] if secret_key else 'не установлен'}")
    logger.info(f"AWS_REGION: {region}")
    
    if not access_key or not secret_key:
        logger.error("Учетные данные AWS не установлены!")
        return
    
    # Тестируем подключение
    if test_dynamodb_connection():
        logger.info("Все тесты прошли успешно!")
    else:
        logger.error("Тесты завершились с ошибками.")

if __name__ == '__main__':
    main()
