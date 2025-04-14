#!/usr/bin/env python3
"""
Скрипт для проверки текущего состояния таблиц DynamoDB.
Выводит информацию о таблицах, количестве элементов и размере данных.
"""
import os
import json
import logging
import boto3
from tabulate import tabulate
from datetime import datetime

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
)
logger = logging.getLogger(__name__)

# Загрузка настроек AWS из переменных окружения
AWS_ACCESS_KEY_ID = os.environ.get('AWS_ACCESS_KEY_ID')
AWS_SECRET_ACCESS_KEY = os.environ.get('AWS_SECRET_ACCESS_KEY')
AWS_REGION = os.environ.get('AWS_REGION', 'eu-north-1')
AWS_DYNAMODB_ENDPOINT = os.environ.get('AWS_DYNAMODB_ENDPOINT', None)
DYNAMODB_TABLE_PREFIX = os.environ.get('DYNAMODB_TABLE_PREFIX', 'Tarot-')

def get_dynamodb_client():
    """
    Создает и возвращает клиент DynamoDB.
    
    Returns:
        boto3.client: Клиент DynamoDB
    """
    kwargs = {}
    if AWS_DYNAMODB_ENDPOINT:
        kwargs['endpoint_url'] = AWS_DYNAMODB_ENDPOINT
    
    if AWS_ACCESS_KEY_ID and AWS_SECRET_ACCESS_KEY:
        return boto3.client(
            'dynamodb',
            aws_access_key_id=AWS_ACCESS_KEY_ID,
            aws_secret_access_key=AWS_SECRET_ACCESS_KEY,
            region_name=AWS_REGION,
            **kwargs
        )
    else:
        # Использовать настройки по умолчанию или из профиля
        return boto3.client('dynamodb', region_name=AWS_REGION, **kwargs)

def get_dynamodb_resource():
    """
    Создает и возвращает ресурс DynamoDB.
    
    Returns:
        boto3.resource: Ресурс DynamoDB
    """
    kwargs = {}
    if AWS_DYNAMODB_ENDPOINT:
        kwargs['endpoint_url'] = AWS_DYNAMODB_ENDPOINT
    
    if AWS_ACCESS_KEY_ID and AWS_SECRET_ACCESS_KEY:
        return boto3.resource(
            'dynamodb',
            aws_access_key_id=AWS_ACCESS_KEY_ID,
            aws_secret_access_key=AWS_SECRET_ACCESS_KEY,
            region_name=AWS_REGION,
            **kwargs
        )
    else:
        # Использовать настройки по умолчанию или из профиля
        return boto3.resource('dynamodb', region_name=AWS_REGION, **kwargs)

def get_all_tables(dynamodb_client):
    """
    Получает список всех таблиц DynamoDB.
    
    Args:
        dynamodb_client: Клиент DynamoDB
        
    Returns:
        list: Список имен таблиц
    """
    response = dynamodb_client.list_tables()
    tables = response.get('TableNames', [])
    
    # Если список неполный (есть маркер пагинации), продолжаем запрашивать таблицы
    while 'LastEvaluatedTableName' in response:
        response = dynamodb_client.list_tables(
            ExclusiveStartTableName=response['LastEvaluatedTableName']
        )
        tables.extend(response.get('TableNames', []))
    
    # Фильтруем таблицы по префиксу, если указан
    if DYNAMODB_TABLE_PREFIX:
        tables = [table for table in tables if table.startswith(DYNAMODB_TABLE_PREFIX)]
    
    logger.info(f"Найдено {len(tables)} таблиц: {', '.join(tables)}")
    return tables

def get_table_info(table_name, dynamodb_client):
    """
    Получает информацию о таблице DynamoDB.
    
    Args:
        table_name (str): Имя таблицы
        dynamodb_client: Клиент DynamoDB
        
    Returns:
        dict: Информация о таблице
    """
    logger.info(f"Получение информации о таблице: {table_name}")
    
    try:
        # Получаем описание таблицы
        response = dynamodb_client.describe_table(TableName=table_name)
        table_info = response.get('Table', {})
        
        # Считаем количество элементов в таблице
        item_count = table_info.get('ItemCount', 0)
        
        # Получаем размер таблицы
        size_bytes = table_info.get('TableSizeBytes', 0)
        
        # Формируем информацию о таблице
        info = {
            'TableName': table_name,
            'ItemCount': item_count,
            'SizeBytes': size_bytes,
            'SizeMB': round(size_bytes / (1024 * 1024), 2),
            'Status': table_info.get('TableStatus', 'UNKNOWN'),
            'CreationDateTime': table_info.get('CreationDateTime', '').isoformat() if table_info.get('CreationDateTime') else '',
            'KeySchema': table_info.get('KeySchema', []),
            'AttributeDefinitions': table_info.get('AttributeDefinitions', []),
            'GlobalSecondaryIndexes': table_info.get('GlobalSecondaryIndexes', []),
            'BillingMode': table_info.get('BillingModeSummary', {}).get('BillingMode', 'PAY_PER_REQUEST'),
        }
        
        return info
    except Exception as e:
        logger.error(f"Ошибка при получении информации о таблице {table_name}: {e}")
        return {
            'TableName': table_name,
            'ItemCount': 0,
            'SizeBytes': 0,
            'SizeMB': 0,
            'Status': 'ERROR',
            'CreationDateTime': '',
            'KeySchema': [],
            'AttributeDefinitions': [],
            'GlobalSecondaryIndexes': [],
            'BillingMode': 'UNKNOWN',
            'Error': str(e),
        }

def get_all_tables_info():
    """
    Получает информацию о всех таблицах DynamoDB.
    
    Returns:
        list: Список информации о таблицах
    """
    logger.info("Получение информации о всех таблицах DynamoDB")
    
    # Создаем клиент DynamoDB
    try:
        dynamodb_client = get_dynamodb_client()
    except Exception as e:
        logger.error(f"Ошибка при создании клиента DynamoDB: {e}")
        return []
    
    # Получаем список всех таблиц
    try:
        tables = get_all_tables(dynamodb_client)
    except Exception as e:
        logger.error(f"Ошибка при получении списка таблиц: {e}")
        return []
    
    if not tables:
        logger.warning("Таблицы не найдены")
        return []
    
    # Получаем информацию о каждой таблице
    tables_info = []
    for table_name in tables:
        try:
            info = get_table_info(table_name, dynamodb_client)
            tables_info.append(info)
        except Exception as e:
            logger.error(f"Ошибка при получении информации о таблице {table_name}: {e}")
    
    logger.info(f"Получена информация о {len(tables_info)} таблицах")
    return tables_info

def main():
    """Основная функция скрипта."""
    try:
        # Получаем информацию о всех таблицах
        tables_info = get_all_tables_info()
        
        if not tables_info:
            print("Таблицы не найдены или произошла ошибка при получении информации")
            return
        
        # Формируем таблицу для вывода
        table_data = []
        for info in tables_info:
            table_data.append([
                info['TableName'],
                info['ItemCount'],
                info['SizeMB'],
                info['Status'],
                info['CreationDateTime'] if 'CreationDateTime' in info else '',
                info['BillingMode'],
                len(info.get('GlobalSecondaryIndexes', [])),
            ])
        
        # Выводим таблицу
        headers = ['Имя таблицы', 'Элементов', 'Размер (МБ)', 'Статус', 'Дата создания', 'Режим биллинга', 'GSIs']
        print(tabulate(table_data, headers=headers, tablefmt='grid'))
        
        # Сохраняем информацию в JSON-файл
        output_file = f"dynamodb_tables_info_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(tables_info, f, ensure_ascii=False, indent=2, default=str)
        
        print(f"\nПодробная информация сохранена в файл: {output_file}")
    except Exception as e:
        logger.error(f"Необработанная ошибка: {e}", exc_info=True)
        print(f"Произошла ошибка: {e}")

if __name__ == '__main__':
    main()