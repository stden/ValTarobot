#!/usr/bin/env python3
"""
Скрипт для проверки созданных таблиц DynamoDB.
"""
import os
import sys
import logging
import boto3
from botocore.exceptions import ClientError

# Импорт конфигурации
from config import AWS_REGION, TABLE_PREFIX

# Настройка логирования
logging.basicConfig(level=logging.INFO, 
                    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Настройки
REGION = AWS_REGION

# Имена таблиц
CARDS_TABLE = f"{TABLE_PREFIX}Cards"
USERS_TABLE = f"{TABLE_PREFIX}Users"
READINGS_TABLE = f"{TABLE_PREFIX}Readings"
BOT_TEXTS_TABLE = f"{TABLE_PREFIX}BotTexts"

def check_tables():
    """Проверяет существующие таблицы DynamoDB."""
    try:
        # Создаем клиент для DynamoDB
        dynamodb = boto3.resource('dynamodb', region_name=REGION)
        
        # Получаем список таблиц
        tables = list(dynamodb.tables.all())
        existing_tables = [t.table_name for t in tables]
        
        logger.info(f"Подключение к DynamoDB успешно. Найдено таблиц: {len(tables)}")
        for table in tables:
            logger.info(f"Таблица: {table.table_name}")
        
        # Проверяем необходимые таблицы
        all_required_tables_exist = True
        for table_name in [CARDS_TABLE, USERS_TABLE, READINGS_TABLE, BOT_TEXTS_TABLE]:
            if table_name in existing_tables:
                logger.info(f"Таблица {table_name} существует.")
            else:
                logger.info(f"Таблица {table_name} отсутствует.")
                all_required_tables_exist = False
        
        if all_required_tables_exist:
            logger.info("Все необходимые таблицы существуют.")
        else:
            logger.warning("Некоторые необходимые таблицы отсутствуют.")
        
        return all_required_tables_exist
    except Exception as e:
        logger.error(f"Ошибка при проверке таблиц: {e}")
        return False

if __name__ == "__main__":
    if check_tables():
        sys.exit(0)
    else:
        sys.exit(1)