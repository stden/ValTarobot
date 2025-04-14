#!/usr/bin/env python3
"""
Скрипт для экспорта всех таблиц DynamoDB в JSON-файлы.
Используйте этот скрипт для создания резервных копий данных DynamoDB.
"""
import os
import json
import logging
import boto3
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

# Директория для хранения дампов
DUMP_DIR = 'dynamodb_dumps'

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

def convert_dynamodb_item_to_python(item):
    """
    Преобразует элемент DynamoDB в обычный Python-объект.
    
    Args:
        item (dict): Элемент DynamoDB
        
    Returns:
        dict: Python-объект
    """
    result = {}
    for key, value in item.items():
        # Преобразуем различные типы данных DynamoDB
        if 'S' in value:  # String
            result[key] = value['S']
        elif 'N' in value:  # Number
            try:
                result[key] = int(value['N'])
            except ValueError:
                result[key] = float(value['N'])
        elif 'BOOL' in value:  # Boolean
            result[key] = value['BOOL']
        elif 'NULL' in value:  # Null
            result[key] = None
        elif 'L' in value:  # List
            result[key] = [convert_dynamodb_item_to_python({'item': item}) for item in value['L']]
        elif 'M' in value:  # Map
            result[key] = convert_dynamodb_item_to_python(value['M'])
        elif 'SS' in value:  # String Set
            result[key] = list(value['SS'])
        elif 'NS' in value:  # Number Set
            try:
                result[key] = [int(n) for n in value['NS']]
            except ValueError:
                result[key] = [float(n) for n in value['NS']]
        elif 'BS' in value:  # Binary Set
            result[key] = value['BS']
    
    return result

def dump_table_to_json(table_name, dynamodb_client):
    """
    Экспортирует содержимое таблицы DynamoDB в JSON-файл.
    
    Args:
        table_name (str): Имя таблицы
        dynamodb_client: Клиент DynamoDB
        
    Returns:
        str: Путь к созданному файлу
    """
    logger.info(f"Экспорт таблицы: {table_name}")
    
    # Получаем все элементы таблицы
    items = []
    response = dynamodb_client.scan(TableName=table_name)
    items.extend(response.get('Items', []))
    
    # Если список неполный (есть маркер пагинации), продолжаем сканирование
    while 'LastEvaluatedKey' in response:
        response = dynamodb_client.scan(
            TableName=table_name,
            ExclusiveStartKey=response['LastEvaluatedKey']
        )
        items.extend(response.get('Items', []))
    
    # Преобразуем элементы DynamoDB в обычные Python-объекты
    python_items = [convert_dynamodb_item_to_python(item) for item in items]
    
    # Создаем директорию для дампов, если она не существует
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    dump_dir = f"{DUMP_DIR}/{timestamp}"
    os.makedirs(dump_dir, exist_ok=True)
    
    # Записываем данные в JSON-файл
    filename = f"{dump_dir}/{table_name}.json"
    with open(filename, 'w', encoding='utf-8') as f:
        json.dump(python_items, f, ensure_ascii=False, indent=2)
    
    logger.info(f"Экспортировано {len(python_items)} элементов в файл: {filename}")
    return filename

def get_table_schema(table_name, dynamodb_client):
    """
    Получает схему таблицы DynamoDB.
    
    Args:
        table_name (str): Имя таблицы
        dynamodb_client: Клиент DynamoDB
        
    Returns:
        dict: Схема таблицы
    """
    response = dynamodb_client.describe_table(TableName=table_name)
    return response.get('Table', {})

def export_table_schema(table_name, dynamodb_client, timestamp):
    """
    Экспортирует схему таблицы DynamoDB в JSON-файл.
    
    Args:
        table_name (str): Имя таблицы
        dynamodb_client: Клиент DynamoDB
        timestamp (str): Временная метка для имени директории
        
    Returns:
        str: Путь к созданному файлу
    """
    logger.info(f"Экспорт схемы таблицы: {table_name}")
    
    # Получаем схему таблицы
    schema = get_table_schema(table_name, dynamodb_client)
    
    # Создаем директорию для схем, если она не существует
    schema_dir = f"{DUMP_DIR}/{timestamp}/schemas"
    os.makedirs(schema_dir, exist_ok=True)
    
    # Записываем схему в JSON-файл
    filename = f"{schema_dir}/{table_name}_schema.json"
    with open(filename, 'w', encoding='utf-8') as f:
        json.dump(schema, f, ensure_ascii=False, indent=2)
    
    logger.info(f"Схема таблицы экспортирована в файл: {filename}")
    return filename

def dump_all_tables():
    """
    Экспортирует все таблицы DynamoDB в JSON-файлы.
    
    Returns:
        list: Список путей к созданным файлам
    """
    logger.info("Начало экспорта таблиц DynamoDB")
    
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
    
    # Создаем временную метку для имени директории
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    
    # Экспортируем каждую таблицу
    dump_files = []
    for table_name in tables:
        try:
            # Экспортируем данные таблицы
            dump_file = dump_table_to_json(table_name, dynamodb_client)
            dump_files.append(dump_file)
            
            # Экспортируем схему таблицы
            schema_file = export_table_schema(table_name, dynamodb_client, timestamp)
            dump_files.append(schema_file)
        except Exception as e:
            logger.error(f"Ошибка при экспорте таблицы {table_name}: {e}")
    
    # Создаем информационный файл о дампе
    info_file = f"{DUMP_DIR}/{timestamp}/dump_info.json"
    with open(info_file, 'w', encoding='utf-8') as f:
        info = {
            'timestamp': datetime.now().isoformat(),
            'tables': tables,
            'aws_region': AWS_REGION,
            'table_prefix': DYNAMODB_TABLE_PREFIX,
        }
        json.dump(info, f, ensure_ascii=False, indent=2)
    
    dump_files.append(info_file)
    
    logger.info(f"Экспорт завершен. Создано {len(dump_files)} файлов.")
    return dump_files

def main():
    """Основная функция скрипта."""
    try:
        dump_files = dump_all_tables()
        if dump_files:
            print(f"Экспорт успешно завершен. Создано {len(dump_files)} файлов:")
            for file in dump_files:
                print(f"  - {file}")
        else:
            print("Экспорт не выполнен. Проверьте журнал ошибок.")
    except Exception as e:
        logger.error(f"Необработанная ошибка: {e}", exc_info=True)
        print(f"Произошла ошибка: {e}")

if __name__ == '__main__':
    main()