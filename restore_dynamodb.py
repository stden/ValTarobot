#!/usr/bin/env python3
"""
Скрипт для восстановления данных DynamoDB из JSON-файлов.
Используйте этот скрипт для восстановления данных после экспорта.
"""
import os
import json
import argparse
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

def convert_python_to_dynamodb_item(item):
    """
    Преобразует Python-объект в элемент DynamoDB.
    
    Args:
        item (dict): Python-объект
        
    Returns:
        dict: Элемент DynamoDB
    """
    result = {}
    for key, value in item.items():
        if value is None:
            result[key] = {'NULL': True}
        elif isinstance(value, str):
            result[key] = {'S': value}
        elif isinstance(value, (int, float)):
            result[key] = {'N': str(value)}
        elif isinstance(value, bool):
            result[key] = {'BOOL': value}
        elif isinstance(value, list):
            if all(isinstance(item, str) for item in value):
                result[key] = {'SS': value}
            elif all(isinstance(item, (int, float)) for item in value):
                result[key] = {'NS': [str(item) for item in value]}
            else:
                result[key] = {'L': [convert_python_to_dynamodb_item({'item': item})['item'] for item in value]}
        elif isinstance(value, dict):
            result[key] = {'M': convert_python_to_dynamodb_item(value)}
        else:
            # Для неизвестных типов преобразуем в строку
            result[key] = {'S': str(value)}
    
    return result

def create_table_from_schema(table_name, schema_file, dynamodb_client):
    """
    Создает таблицу DynamoDB из схемы.
    
    Args:
        table_name (str): Имя таблицы
        schema_file (str): Путь к файлу со схемой
        dynamodb_client: Клиент DynamoDB
        
    Returns:
        bool: True, если таблица успешно создана, иначе False
    """
    logger.info(f"Создание таблицы: {table_name}")
    
    # Проверяем, существует ли таблица
    try:
        dynamodb_client.describe_table(TableName=table_name)
        logger.warning(f"Таблица {table_name} уже существует")
        return False
    except dynamodb_client.exceptions.ResourceNotFoundException:
        # Таблица не существует, можно создавать
        pass
    
    # Загружаем схему из файла
    try:
        with open(schema_file, 'r', encoding='utf-8') as f:
            schema = json.load(f)
    except Exception as e:
        logger.error(f"Ошибка при чтении файла схемы {schema_file}: {e}")
        return False
    
    # Извлекаем необходимые параметры для создания таблицы
    create_params = {
        'TableName': table_name,
        'KeySchema': schema.get('KeySchema', []),
        'AttributeDefinitions': schema.get('AttributeDefinitions', []),
        'BillingMode': schema.get('BillingMode', 'PAY_PER_REQUEST'),
    }
    
    # Если используется PROVISIONED режим, добавляем параметры пропускной способности
    if schema.get('BillingMode') == 'PROVISIONED':
        provisioned_throughput = schema.get('ProvisionedThroughput', {})
        create_params['ProvisionedThroughput'] = {
            'ReadCapacityUnits': provisioned_throughput.get('ReadCapacityUnits', 5),
            'WriteCapacityUnits': provisioned_throughput.get('WriteCapacityUnits', 5),
        }
    
    # Добавляем GSI, если они есть
    gsis = schema.get('GlobalSecondaryIndexes', [])
    if gsis:
        create_params['GlobalSecondaryIndexes'] = []
        for gsi in gsis:
            gsi_params = {
                'IndexName': gsi['IndexName'],
                'KeySchema': gsi['KeySchema'],
                'Projection': gsi['Projection'],
            }
            
            # Если используется PROVISIONED режим, добавляем параметры пропускной способности для GSI
            if schema.get('BillingMode') == 'PROVISIONED':
                gsi_provisioned_throughput = gsi.get('ProvisionedThroughput', {})
                gsi_params['ProvisionedThroughput'] = {
                    'ReadCapacityUnits': gsi_provisioned_throughput.get('ReadCapacityUnits', 5),
                    'WriteCapacityUnits': gsi_provisioned_throughput.get('WriteCapacityUnits', 5),
                }
            
            create_params['GlobalSecondaryIndexes'].append(gsi_params)
    
    # Создаем таблицу
    try:
        response = dynamodb_client.create_table(**create_params)
        logger.info(f"Таблица {table_name} создана успешно")
        
        # Ждем, пока таблица станет активной
        logger.info(f"Ожидание активации таблицы {table_name}...")
        waiter = dynamodb_client.get_waiter('table_exists')
        waiter.wait(TableName=table_name)
        
        logger.info(f"Таблица {table_name} активирована")
        return True
    except Exception as e:
        logger.error(f"Ошибка при создании таблицы {table_name}: {e}")
        return False

def restore_table_data(table_name, data_file, dynamodb_client):
    """
    Восстанавливает данные таблицы DynamoDB из JSON-файла.
    
    Args:
        table_name (str): Имя таблицы
        data_file (str): Путь к файлу с данными
        dynamodb_client: Клиент DynamoDB
        
    Returns:
        int: Количество успешно восстановленных элементов
    """
    logger.info(f"Восстановление данных таблицы: {table_name}")
    
    # Загружаем данные из файла
    try:
        with open(data_file, 'r', encoding='utf-8') as f:
            items = json.load(f)
    except Exception as e:
        logger.error(f"Ошибка при чтении файла данных {data_file}: {e}")
        return 0
    
    if not items:
        logger.warning(f"Файл данных {data_file} не содержит элементов")
        return 0
    
    # Преобразуем элементы в формат DynamoDB и загружаем их в таблицу
    success_count = 0
    for item in items:
        try:
            dynamodb_item = convert_python_to_dynamodb_item(item)
            dynamodb_client.put_item(
                TableName=table_name,
                Item=dynamodb_item
            )
            success_count += 1
        except Exception as e:
            logger.error(f"Ошибка при загрузке элемента в таблицу {table_name}: {e}")
    
    logger.info(f"Восстановлено {success_count} из {len(items)} элементов в таблице {table_name}")
    return success_count

def restore_from_dump(dump_dir, dynamodb_client):
    """
    Восстанавливает таблицы DynamoDB из экспортированных файлов.
    
    Args:
        dump_dir (str): Путь к директории с дампом
        dynamodb_client: Клиент DynamoDB
        
    Returns:
        dict: Статистика восстановления
    """
    logger.info(f"Начало восстановления из директории: {dump_dir}")
    
    # Проверяем наличие директории с дампом
    if not os.path.isdir(dump_dir):
        logger.error(f"Директория {dump_dir} не существует")
        return {'status': 'error', 'message': f"Директория {dump_dir} не существует"}
    
    # Проверяем наличие информационного файла
    info_file = os.path.join(dump_dir, 'dump_info.json')
    if not os.path.isfile(info_file):
        logger.error(f"Информационный файл {info_file} не найден")
        return {'status': 'error', 'message': f"Информационный файл {info_file} не найден"}
    
    # Загружаем информацию о дампе
    try:
        with open(info_file, 'r', encoding='utf-8') as f:
            dump_info = json.load(f)
    except Exception as e:
        logger.error(f"Ошибка при чтении информационного файла {info_file}: {e}")
        return {'status': 'error', 'message': f"Ошибка при чтении информационного файла: {e}"}
    
    # Проверяем директорию со схемами
    schema_dir = os.path.join(dump_dir, 'schemas')
    if not os.path.isdir(schema_dir):
        logger.error(f"Директория со схемами {schema_dir} не найдена")
        return {'status': 'error', 'message': f"Директория со схемами {schema_dir} не найдена"}
    
    # Статистика восстановления
    stats = {
        'tables_restored': 0,
        'tables_failed': 0,
        'items_restored': 0,
        'start_time': datetime.now().isoformat(),
    }
    
    # Восстанавливаем каждую таблицу
    tables = dump_info.get('tables', [])
    for table_name in tables:
        # Путь к файлу со схемой
        schema_file = os.path.join(schema_dir, f"{table_name}_schema.json")
        if not os.path.isfile(schema_file):
            logger.error(f"Файл схемы {schema_file} не найден")
            stats['tables_failed'] += 1
            continue
        
        # Путь к файлу с данными
        data_file = os.path.join(dump_dir, f"{table_name}.json")
        if not os.path.isfile(data_file):
            logger.error(f"Файл данных {data_file} не найден")
            stats['tables_failed'] += 1
            continue
        
        # Создаем таблицу
        table_created = create_table_from_schema(table_name, schema_file, dynamodb_client)
        
        # Восстанавливаем данные
        items_restored = restore_table_data(table_name, data_file, dynamodb_client)
        
        if items_restored > 0:
            stats['tables_restored'] += 1
            stats['items_restored'] += items_restored
        else:
            stats['tables_failed'] += 1
    
    # Записываем статистику восстановления
    stats['end_time'] = datetime.now().isoformat()
    stats['status'] = 'success' if stats['tables_restored'] > 0 else 'error'
    
    restore_stats_file = os.path.join(dump_dir, 'restore_stats.json')
    with open(restore_stats_file, 'w', encoding='utf-8') as f:
        json.dump(stats, f, ensure_ascii=False, indent=2)
    
    logger.info(f"Восстановление завершено. Статистика записана в файл: {restore_stats_file}")
    return stats

def main():
    """Основная функция скрипта."""
    parser = argparse.ArgumentParser(description='Восстановление данных DynamoDB из JSON-файлов')
    parser.add_argument('--dump-dir', required=True, help='Путь к директории с дампом')
    parser.add_argument('--confirm', action='store_true', help='Подтверждение восстановления без запроса')
    
    args = parser.parse_args()
    
    # Проверяем наличие директории с дампом
    if not os.path.isdir(args.dump_dir):
        print(f"Ошибка: Директория {args.dump_dir} не существует")
        return
    
    # Запрашиваем подтверждение
    if not args.confirm:
        confirmation = input(f"Вы уверены, что хотите восстановить данные из {args.dump_dir}? (y/n) ")
        if confirmation.lower() != 'y':
            print("Восстановление отменено")
            return
    
    try:
        # Создаем клиент DynamoDB
        dynamodb_client = get_dynamodb_client()
        
        # Восстанавливаем данные
        stats = restore_from_dump(args.dump_dir, dynamodb_client)
        
        if stats.get('status') == 'success':
            print(f"Восстановление успешно завершено.")
            print(f"Восстановлено таблиц: {stats.get('tables_restored')}")
            print(f"Восстановлено элементов: {stats.get('items_restored')}")
        else:
            print(f"Ошибка при восстановлении: {stats.get('message', 'Неизвестная ошибка')}")
    except Exception as e:
        logger.error(f"Необработанная ошибка: {e}", exc_info=True)
        print(f"Произошла ошибка: {e}")

if __name__ == '__main__':
    main()