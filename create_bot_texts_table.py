#!/usr/bin/env python3
"""
Скрипт для создания таблицы BotTexts в DynamoDB.
"""
import os
import logging
import boto3
from botocore.exceptions import ClientError

# Импорт конфигурации
from config import AWS_REGION, TABLE_PREFIX

# Настройка логирования
logging.basicConfig(level=logging.INFO, 
                    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Имя таблицы
BOT_TEXTS_TABLE = f"{TABLE_PREFIX}BotTexts"

def create_bot_texts_table():
    """Создает таблицу BotTexts, если она не существует."""
    # Создаем клиент для DynamoDB
    dynamodb = boto3.resource('dynamodb', region_name=AWS_REGION)
    
    # Проверяем, существует ли таблица
    existing_tables = [t.table_name for t in dynamodb.tables.all()]
    
    if BOT_TEXTS_TABLE in existing_tables:
        logger.info(f"Таблица {BOT_TEXTS_TABLE} уже существует.")
        return True
    
    try:
        # Создаем таблицу
        table = dynamodb.create_table(
            TableName=BOT_TEXTS_TABLE,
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
        table.meta.client.get_waiter('table_exists').wait(TableName=BOT_TEXTS_TABLE)
        logger.info(f"Таблица {BOT_TEXTS_TABLE} успешно создана.")
        return True
    except ClientError as e:
        logger.error(f"Ошибка при создании таблицы {BOT_TEXTS_TABLE}: {e}")
        return False

if __name__ == "__main__":
    create_bot_texts_table()