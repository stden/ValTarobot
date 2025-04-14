#!/usr/bin/env python3
"""
Скрипт для настройки локальных таблиц DynamoDB для разработки.
Использует локальную версию DynamoDB, которая должна быть запущена отдельно.
"""

import os
import sys
import logging
import boto3
from botocore.exceptions import ClientError

# Настройка логирования
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

# Параметры для локального DynamoDB
DYNAMODB_LOCAL_PORT = os.environ.get("DYNAMODB_LOCAL_PORT", "8000")
DYNAMODB_LOCAL_HOST = os.environ.get("DYNAMODB_LOCAL_HOST", "localhost")
DYNAMODB_LOCAL_ENDPOINT = f"http://{DYNAMODB_LOCAL_HOST}:{DYNAMODB_LOCAL_PORT}"

# Фиктивные учетные данные для локального DynamoDB
FAKE_ACCESS_KEY = "fakeAccessKeyId"
FAKE_SECRET_KEY = "fakeSecretAccessKey"
FAKE_REGION = "us-east-1"  # Фиктивный регион для локального тестирования

def create_dynamodb_client():
    """
    Создает клиент для локального DynamoDB.
    """
    # Устанавливаем фиктивные учетные данные для локального DynamoDB
    os.environ["AWS_ACCESS_KEY_ID"] = FAKE_ACCESS_KEY
    os.environ["AWS_SECRET_ACCESS_KEY"] = FAKE_SECRET_KEY
    os.environ["AWS_DEFAULT_REGION"] = FAKE_REGION
    
    # Создаем клиент для локального DynamoDB
    dynamodb = boto3.resource(
        "dynamodb",
        endpoint_url=DYNAMODB_LOCAL_ENDPOINT,
        region_name=FAKE_REGION
    )
    
    return dynamodb

def create_table(dynamodb, table_name, key_schema, attribute_definitions):
    """
    Создает таблицу в DynamoDB.
    
    Args:
        dynamodb: Ресурс DynamoDB
        table_name: Название таблицы
        key_schema: Схема ключей таблицы
        attribute_definitions: Определения атрибутов
        
    Returns:
        bool: True если таблица создана успешно, False в противном случае
    """
    try:
        table = dynamodb.create_table(
            TableName=table_name,
            KeySchema=key_schema,
            AttributeDefinitions=attribute_definitions,
            ProvisionedThroughput={"ReadCapacityUnits": 5, "WriteCapacityUnits": 5}
        )
        logger.info(f"Создана таблица {table_name}")
        return True
    except ClientError as e:
        if e.response["Error"]["Code"] == "ResourceInUseException":
            logger.info(f"Таблица {table_name} уже существует")
            return True
        else:
            logger.error(f"Ошибка при создании таблицы {table_name}: {e}")
            return False

def wait_for_table_active(dynamodb, table_name, max_retries=10, delay=1):
    """
    Ждет, пока таблица станет активной.
    
    Args:
        dynamodb: Ресурс DynamoDB
        table_name: Название таблицы
        max_retries: Максимальное количество попыток
        delay: Задержка между попытками в секундах
        
    Returns:
        bool: True если таблица активна, False в противном случае
    """
    import time
    
    retries = 0
    while retries < max_retries:
        try:
            table = dynamodb.Table(table_name)
            if table.table_status == "ACTIVE":
                logger.info(f"Таблица {table_name} активна")
                return True
        except ClientError as e:
            logger.error(f"Ошибка при проверке статуса таблицы {table_name}: {e}")
            return False
        
        logger.info(f"Ожидание активации таблицы {table_name}... (попытка {retries + 1}/{max_retries})")
        time.sleep(delay)
        retries += 1
    
    logger.error(f"Таблица {table_name} не стала активной после {max_retries} попыток")
    return False

def setup_dynamodb_tables():
    """
    Настраивает таблицы DynamoDB для локального тестирования.
    
    Returns:
        int: 0 в случае успеха, 1 в случае ошибки
    """
    logger.info("Настройка локальных таблиц DynamoDB...")
    
    try:
        # Создаем клиент
        dynamodb = create_dynamodb_client()
        
        # Таблицы для Tarot Bot
        tables = [
            {
                "name": "Tarot-Cards",
                "key_schema": [{"AttributeName": "id", "KeyType": "HASH"}],
                "attribute_definitions": [{"AttributeName": "id", "AttributeType": "S"}]
            },
            {
                "name": "Tarot-BotTexts",
                "key_schema": [{"AttributeName": "key", "KeyType": "HASH"}],
                "attribute_definitions": [{"AttributeName": "key", "AttributeType": "S"}]
            },
            {
                "name": "Tarot-Buttons",
                "key_schema": [{"AttributeName": "key", "KeyType": "HASH"}],
                "attribute_definitions": [{"AttributeName": "key", "AttributeType": "S"}]
            },
            {
                "name": "Tarot-Users",
                "key_schema": [{"AttributeName": "user_id", "KeyType": "HASH"}],
                "attribute_definitions": [{"AttributeName": "user_id", "AttributeType": "N"}]
            },
            {
                "name": "Tarot-Readings",
                "key_schema": [
                    {"AttributeName": "user_id", "KeyType": "HASH"},
                    {"AttributeName": "created_at", "KeyType": "RANGE"}
                ],
                "attribute_definitions": [
                    {"AttributeName": "user_id", "AttributeType": "N"},
                    {"AttributeName": "created_at", "AttributeType": "S"}
                ]
            },
            {
                "name": "Tarot-Messages",
                "key_schema": [
                    {"AttributeName": "user_id", "KeyType": "HASH"},
                    {"AttributeName": "timestamp", "KeyType": "RANGE"}
                ],
                "attribute_definitions": [
                    {"AttributeName": "user_id", "AttributeType": "N"},
                    {"AttributeName": "timestamp", "AttributeType": "S"}
                ]
            }
        ]
        
        # Создаем таблицы
        success = True
        for table in tables:
            table_success = create_table(
                dynamodb,
                table["name"],
                table["key_schema"],
                table["attribute_definitions"]
            )
            success = success and table_success
        
        if not success:
            logger.error("Не все таблицы были созданы успешно")
            return 1
        
        # Проверяем, что таблицы активны
        for table in tables:
            wait_for_table_active(dynamodb, table["name"])
        
        # Выводим список таблиц для проверки
        client = boto3.client(
            "dynamodb",
            endpoint_url=DYNAMODB_LOCAL_ENDPOINT,
            region_name=FAKE_REGION,
            aws_access_key_id=FAKE_ACCESS_KEY,
            aws_secret_access_key=FAKE_SECRET_KEY
        )
        
        response = client.list_tables()
        logger.info(f"Список таблиц: {response['TableNames']}")
        
        logger.info("Настройка локальных таблиц DynamoDB завершена успешно")
        return 0
    except Exception as e:
        logger.error(f"Ошибка при настройке таблиц DynamoDB: {e}")
        return 1

if __name__ == "__main__":
    # Проверяем, запущен ли DynamoDB Local
    try:
        import requests
        response = requests.get(DYNAMODB_LOCAL_ENDPOINT)
        if response.status_code != 200:
            logger.error(f"DynamoDB Local не доступен по адресу {DYNAMODB_LOCAL_ENDPOINT}")
            logger.error("Убедитесь, что DynamoDB Local запущен и доступен")
            logger.error("Инструкции по запуску DynamoDB Local: https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/DynamoDBLocal.html")
            sys.exit(1)
    except requests.exceptions.ConnectionError:
        logger.error(f"Не удалось подключиться к DynamoDB Local по адресу {DYNAMODB_LOCAL_ENDPOINT}")
        logger.error("Убедитесь, что DynamoDB Local запущен и доступен")
        logger.error("Инструкции по запуску DynamoDB Local: https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/DynamoDBLocal.html")
        sys.exit(1)
    
    # Настраиваем таблицы
    sys.exit(setup_dynamodb_tables())