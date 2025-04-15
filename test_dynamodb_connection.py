#!/usr/bin/env python3
"""
Скрипт для проверки подключения к AWS DynamoDB.
"""
import os
import boto3
import logging
from botocore.exceptions import ClientError
from pynamodb.connection import Connection
# PynamoDB не имеет ConnectionError, используем встроенный
from pynamodb.exceptions import PynamoDBException

# Настройка логирования
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", 
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Проверка наличия переменных окружения
AWS_ACCESS_KEY_ID = os.environ.get("AWS_ACCESS_KEY_ID")
AWS_SECRET_ACCESS_KEY = os.environ.get("AWS_SECRET_ACCESS_KEY")
AWS_REGION = os.environ.get("AWS_REGION", "us-east-1")

def test_boto3_connection():
    """
    Проверка подключения с использованием boto3.
    """
    logger.info("Проверка подключения к AWS DynamoDB с использованием boto3...")
    
    try:
        # Создание клиента DynamoDB
        dynamodb = boto3.resource(
            'dynamodb',
            region_name=AWS_REGION,
            aws_access_key_id=AWS_ACCESS_KEY_ID,
            aws_secret_access_key=AWS_SECRET_ACCESS_KEY
        )
        
        # Получение списка таблиц
        logger.info("Получение списка таблиц DynamoDB...")
        tables = list(dynamodb.tables.all())
        
        if tables:
            logger.info(f"Успешное подключение к DynamoDB. Найдено {len(tables)} таблиц:")
            for i, table in enumerate(tables, 1):
                logger.info(f"{i}. {table.name}")
        else:
            logger.info("Успешное подключение к DynamoDB. Таблиц не найдено.")
        
        return True
    except ClientError as e:
        logger.error(f"Ошибка подключения к DynamoDB (boto3): {e}")
        return False
    except Exception as e:
        logger.error(f"Неизвестная ошибка (boto3): {e}")
        return False

def test_pynamodb_connection():
    """
    Проверка подключения с использованием PynamoDB.
    """
    logger.info("Проверка подключения к AWS DynamoDB с использованием PynamoDB...")
    
    try:
        # Создание подключения PynamoDB
        connection = Connection(
            region=AWS_REGION,
            aws_access_key_id=AWS_ACCESS_KEY_ID,
            aws_secret_access_key=AWS_SECRET_ACCESS_KEY
        )
        
        # Проверка подключения путем получения списка таблиц
        tables = connection.list_tables()
        
        if tables:
            logger.info(f"Успешное подключение к DynamoDB. Найдено {len(tables)} таблиц:")
            for i, table_name in enumerate(tables, 1):
                logger.info(f"{i}. {table_name}")
        else:
            logger.info("Успешное подключение к DynamoDB. Таблиц не найдено.")
        
        return True
    except PynamoDBException as e:
        logger.error(f"Ошибка подключения к DynamoDB (PynamoDB): {e}")
        return False
    except Exception as e:
        logger.error(f"Неизвестная ошибка (PynamoDB): {e}")
        return False

def create_test_table():
    """
    Создание тестовой таблицы в DynamoDB.
    """
    logger.info("Создание тестовой таблицы в DynamoDB...")
    
    try:
        # Создание клиента DynamoDB
        dynamodb = boto3.resource(
            'dynamodb',
            region_name=AWS_REGION,
            aws_access_key_id=AWS_ACCESS_KEY_ID,
            aws_secret_access_key=AWS_SECRET_ACCESS_KEY
        )
        
        # Проверка, существует ли таблица
        table_name = "TarotBot-Test-Table"
        existing_tables = [t.name for t in dynamodb.tables.all()]
        
        if table_name in existing_tables:
            logger.info(f"Таблица {table_name} уже существует.")
            return True
        
        # Создание таблицы
        table = dynamodb.create_table(
            TableName=table_name,
            KeySchema=[
                {
                    'AttributeName': 'id',
                    'KeyType': 'HASH'  # Partition key
                }
            ],
            AttributeDefinitions=[
                {
                    'AttributeName': 'id',
                    'AttributeType': 'S'
                }
            ],
            ProvisionedThroughput={
                'ReadCapacityUnits': 5,
                'WriteCapacityUnits': 5
            }
        )
        
        # Ожидание создания таблицы
        table.meta.client.get_waiter('table_exists').wait(TableName=table_name)
        
        logger.info(f"Таблица {table_name} успешно создана.")
        return True
    except ClientError as e:
        logger.error(f"Ошибка при создании таблицы: {e}")
        return False
    except Exception as e:
        logger.error(f"Неизвестная ошибка: {e}")
        return False

def main():
    """
    Основная функция для проверки подключения к DynamoDB.
    """
    logger.info("Начало проверки подключения к AWS DynamoDB...")
    
    # Проверка наличия AWS ключей
    if not AWS_ACCESS_KEY_ID or not AWS_SECRET_ACCESS_KEY:
        logger.error("Отсутствуют AWS ключи доступа. Установите переменные окружения AWS_ACCESS_KEY_ID и AWS_SECRET_ACCESS_KEY.")
        return False
    
    logger.info(f"Используемый регион AWS: {AWS_REGION}")
    
    # Проверка подключения с boto3
    boto3_result = test_boto3_connection()
    
    # Проверка подключения с PynamoDB
    pynamodb_result = test_pynamodb_connection()
    
    # Если подключение успешно, пробуем создать тестовую таблицу
    if boto3_result and pynamodb_result:
        create_result = create_test_table()
        
        if create_result:
            logger.info("Все проверки прошли успешно! Подключение к AWS DynamoDB работает корректно.")
        else:
            logger.warning("Подключение работает, но создание таблицы не удалось.")
    else:
        logger.error("Проверка подключения к AWS DynamoDB завершилась с ошибками.")
    
    return boto3_result and pynamodb_result

if __name__ == "__main__":
    main()