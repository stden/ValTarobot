#!/usr/bin/env python3
"""
Скрипт для создания недостающих таблиц DynamoDB.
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
REGION = AWS_REGION  # Северная Европа (Стокгольм)

# Имена таблиц
CARDS_TABLE = f"{TABLE_PREFIX}Cards"
USERS_TABLE = f"{TABLE_PREFIX}Users"
READINGS_TABLE = f"{TABLE_PREFIX}Readings"
BOT_TEXTS_TABLE = f"{TABLE_PREFIX}BotTexts"

def create_users_table(dynamodb):
    """Создает таблицу Users, если она не существует."""
    table_name = USERS_TABLE
    
    # Проверяем, существует ли таблица
    existing_tables = [t.table_name for t in dynamodb.tables.all()]
    if table_name in existing_tables:
        logger.info(f"Таблица {table_name} уже существует.")
        return dynamodb.Table(table_name)
    
    try:
        # Создаем таблицу
        table = dynamodb.create_table(
            TableName=table_name,
            KeySchema=[
                {'AttributeName': 'telegram_id', 'KeyType': 'HASH'}  # Partition key
            ],
            AttributeDefinitions=[
                {'AttributeName': 'telegram_id', 'AttributeType': 'N'}  # N = Number type
            ],
            ProvisionedThroughput={
                'ReadCapacityUnits': 5,
                'WriteCapacityUnits': 5
            }
        )
        
        # Ожидаем, пока таблица будет создана
        table.meta.client.get_waiter('table_exists').wait(TableName=table_name)
        logger.info(f"Таблица {table_name} успешно создана.")
        return table
    except ClientError as e:
        logger.error(f"Ошибка при создании таблицы {table_name}: {e}")
        return None

def create_readings_table(dynamodb):
    """Создает таблицу Readings, если она не существует."""
    table_name = READINGS_TABLE
    
    # Проверяем, существует ли таблица
    existing_tables = [t.table_name for t in dynamodb.tables.all()]
    if table_name in existing_tables:
        logger.info(f"Таблица {table_name} уже существует.")
        return dynamodb.Table(table_name)
    
    try:
        # Создаем таблицу
        table = dynamodb.create_table(
            TableName=table_name,
            KeySchema=[
                {'AttributeName': 'id', 'KeyType': 'HASH'}  # Partition key
            ],
            AttributeDefinitions=[
                {'AttributeName': 'id', 'AttributeType': 'S'},  # S = String type
                {'AttributeName': 'telegram_id', 'AttributeType': 'N'}  # N = Number type
            ],
            GlobalSecondaryIndexes=[
                {
                    'IndexName': 'TelegramIdIndex',
                    'KeySchema': [
                        {'AttributeName': 'telegram_id', 'KeyType': 'HASH'}
                    ],
                    'Projection': {
                        'ProjectionType': 'ALL'
                    },
                    'ProvisionedThroughput': {
                        'ReadCapacityUnits': 5,
                        'WriteCapacityUnits': 5
                    }
                }
            ],
            ProvisionedThroughput={
                'ReadCapacityUnits': 5,
                'WriteCapacityUnits': 5
            }
        )
        
        # Ожидаем, пока таблица будет создана
        table.meta.client.get_waiter('table_exists').wait(TableName=table_name)
        logger.info(f"Таблица {table_name} успешно создана.")
        return table
    except ClientError as e:
        logger.error(f"Ошибка при создании таблицы {table_name}: {e}")
        return None

def create_bot_texts_table(dynamodb):
    """Создает таблицу BotTexts, если она не существует."""
    table_name = BOT_TEXTS_TABLE
    
    # Проверяем, существует ли таблица
    existing_tables = [t.table_name for t in dynamodb.tables.all()]
    if table_name in existing_tables:
        logger.info(f"Таблица {table_name} уже существует.")
        return dynamodb.Table(table_name)
    
    try:
        # Создаем таблицу
        table = dynamodb.create_table(
            TableName=table_name,
            KeySchema=[
                {'AttributeName': 'key', 'KeyType': 'HASH'}  # Partition key
            ],
            AttributeDefinitions=[
                {'AttributeName': 'key', 'AttributeType': 'S'}  # S = String type
            ],
            ProvisionedThroughput={
                'ReadCapacityUnits': 5,
                'WriteCapacityUnits': 5
            }
        )
        
        # Ожидаем, пока таблица будет создана
        table.meta.client.get_waiter('table_exists').wait(TableName=table_name)
        logger.info(f"Таблица {table_name} успешно создана.")
        return table
    except ClientError as e:
        logger.error(f"Ошибка при создании таблицы {table_name}: {e}")
        return None

def main():
    """Основная функция для создания недостающих таблиц."""
    try:
        # Создаем клиент для DynamoDB
        dynamodb = boto3.resource('dynamodb', region_name=REGION)
        
        # Получаем список таблиц для проверки соединения
        tables = list(dynamodb.tables.all())
        existing_tables = [t.table_name for t in tables]
        
        logger.info(f"Подключение к DynamoDB успешно. Найдено таблиц: {len(tables)}")
        for table in tables:
            logger.info(f"Таблица: {table.table_name}")
        
        # Создание недостающих таблиц
        created_tables = []
        
        # Проверяем, существуют ли все требуемые таблицы
        for table_name in [USERS_TABLE, READINGS_TABLE, BOT_TEXTS_TABLE]:
            if table_name not in existing_tables:
                logger.info(f"Необходимо создать таблицу: {table_name}")
                
                if table_name == USERS_TABLE:
                    users_table = create_users_table(dynamodb)
                    if users_table:
                        created_tables.append(USERS_TABLE)
                
                elif table_name == READINGS_TABLE:
                    readings_table = create_readings_table(dynamodb)
                    if readings_table:
                        created_tables.append(READINGS_TABLE)
                
                elif table_name == BOT_TEXTS_TABLE:
                    bot_texts_table = create_bot_texts_table(dynamodb)
                    if bot_texts_table:
                        created_tables.append(BOT_TEXTS_TABLE)
            else:
                logger.info(f"Таблица {table_name} уже существует.")
        
        if created_tables:
            logger.info(f"Создано таблиц: {len(created_tables)}")
            for table in created_tables:
                logger.info(f"  - {table}")
        else:
            logger.info("Все необходимые таблицы уже существуют.")
        
        return True
    except Exception as e:
        logger.error(f"Ошибка: {e}")
        return False

if __name__ == "__main__":
    if main():
        logger.info("Создание недостающих таблиц успешно завершено!")
        sys.exit(0)
    else:
        logger.error("Создание недостающих таблиц завершилось с ошибками.")
        sys.exit(1)