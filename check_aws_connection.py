#!/usr/bin/env python3
"""
Скрипт для проверки подключения к AWS DynamoDB и создания таблиц.
"""
import os
import sys
import boto3
from botocore.exceptions import ClientError
import logging

# Настройка логирования
logging.basicConfig(level=logging.INFO, 
                    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Импорт конфигурации
from config import AWS_REGION, TABLE_PREFIX

# Настройки
REGION = AWS_REGION  # Северная Европа (Стокгольм)

# Имена таблиц
CARDS_TABLE = f"{TABLE_PREFIX}Cards"
USERS_TABLE = f"{TABLE_PREFIX}Users"
READINGS_TABLE = f"{TABLE_PREFIX}Readings"
BOT_TEXTS_TABLE = f"{TABLE_PREFIX}BotTexts"

def check_aws_credentials():
    """Проверяет наличие и корректность учетных данных AWS."""
    aws_access_key = os.environ.get('AWS_ACCESS_KEY_ID')
    aws_secret_key = os.environ.get('AWS_SECRET_ACCESS_KEY')
    
    if not aws_access_key or not aws_secret_key:
        logger.error("Отсутствуют учетные данные AWS. Установите переменные окружения AWS_ACCESS_KEY_ID и AWS_SECRET_ACCESS_KEY.")
        return False
    
    logger.info("Учетные данные AWS найдены.")
    return True

def check_dynamodb_connection():
    """Проверяет подключение к сервису DynamoDB."""
    try:
        # Создаем клиент для DynamoDB
        dynamodb = boto3.resource('dynamodb', region_name=REGION)
        
        # Получаем список таблиц для проверки соединения
        tables = list(dynamodb.tables.all())
        logger.info(f"Успешное подключение к DynamoDB. Найдено таблиц: {len(tables)}")
        
        for table in tables:
            logger.info(f"Таблица: {table.table_name}")
        
        return True, dynamodb
    except ClientError as e:
        logger.error(f"Ошибка при подключении к DynamoDB: {e}")
        return False, None
    except Exception as e:
        logger.error(f"Неизвестная ошибка: {e}")
        return False, None

def create_cards_table(dynamodb):
    """Создает таблицу Cards, если она не существует."""
    table_name = CARDS_TABLE
    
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
                {'AttributeName': 'id', 'AttributeType': 'N'}  # N = Number type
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
    """Основная функция для проверки подключения и создания таблиц."""
    # Проверка учетных данных
    if not check_aws_credentials():
        return False
    
    # Проверка подключения к DynamoDB
    success, dynamodb = check_dynamodb_connection()
    if not success or not dynamodb:
        return False
    
    # Получаем список существующих таблиц
    existing_tables = [t.table_name for t in dynamodb.tables.all()]
    
    # Проверяем, существует ли таблица без префиксов окружения
    if CARDS_TABLE in existing_tables and USERS_TABLE in existing_tables and \
       READINGS_TABLE in existing_tables and BOT_TEXTS_TABLE in existing_tables:
        logger.info("Все необходимые таблицы уже существуют:")
        logger.info(f"  - {CARDS_TABLE}")
        logger.info(f"  - {USERS_TABLE}")
        logger.info(f"  - {READINGS_TABLE}")
        logger.info(f"  - {BOT_TEXTS_TABLE}")
        return True
    
    # Создание таблиц
    created_tables = []
    cards_table = create_cards_table(dynamodb)
    if cards_table:
        created_tables.append(CARDS_TABLE)
    
    users_table = create_users_table(dynamodb)
    if users_table:
        created_tables.append(USERS_TABLE)
    
    readings_table = create_readings_table(dynamodb)
    if readings_table:
        created_tables.append(READINGS_TABLE)
    
    bot_texts_table = create_bot_texts_table(dynamodb)
    if bot_texts_table:
        created_tables.append(BOT_TEXTS_TABLE)
    
    logger.info(f"Создано или проверено таблиц: {len(created_tables)}")
    for table in created_tables:
        logger.info(f"  - {table}")
    
    return True

if __name__ == "__main__":
    if main():
        logger.info("Проверка AWS DynamoDB успешно завершена!")
        sys.exit(0)
    else:
        logger.error("Проверка AWS DynamoDB завершилась с ошибками.")
        sys.exit(1)