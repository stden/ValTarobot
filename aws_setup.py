#!/usr/bin/env python3
"""
Модуль для унифицированной настройки AWS региона и параметров.
Устраняет ошибку NoRegionError: You must specify a region.
"""
import os
import logging
import boto3
import botocore.session
from botocore.exceptions import NoRegionError

# Настройка логирования
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Предпочтительный регион по умолчанию
DEFAULT_REGION = "eu-north-1"

def setup_aws_region(region=None):
    """
    Устанавливает региона AWS для всех последующих вызовов boto3.
    
    Args:
        region (str, optional): Регион для установки. Если не указан, 
            будет использован регион из переменных окружения или значение по умолчанию.
    
    Returns:
        str: Используемый регион AWS
    """
    # Приоритет выбора региона:
    # 1. Параметр функции
    # 2. Переменная окружения AWS_DEFAULT_REGION
    # 3. Значение по умолчанию DEFAULT_REGION
    if region is None:
        region = os.environ.get('AWS_DEFAULT_REGION', DEFAULT_REGION)
    
    # Устанавливаем регион в нескольких местах для максимальной совместимости
    
    # 1. Переменная окружения (самый надежный способ)
    os.environ['AWS_DEFAULT_REGION'] = region
    
    # 2. Настройка boto3 для текущей сессии
    boto3.setup_default_session(region_name=region)
    
    # 3. Настройка для нестандартных клиентов и особых случаев
    botocore_session = botocore.session.get_session()
    botocore_session.set_config_variable('region', region)
    
    logger.info(f"AWS регион настроен: {region}")
    return region

def create_dynamodb_client(region=None, endpoint_url=None):
    """
    Создает DynamoDB клиент с правильно настроенным регионом.
    
    Args:
        region (str, optional): AWS регион. По умолчанию используется 
            установленный глобально или DEFAULT_REGION.
        endpoint_url (str, optional): URL конечной точки DynamoDB, 
            например, для локального DynamoDB.
    
    Returns:
        boto3.client: Клиент DynamoDB
    """
    # Настройка региона
    setup_aws_region(region)
    
    # Параметры клиента
    client_kwargs = {}
    
    # Если указан endpoint_url, добавляем его
    if endpoint_url:
        client_kwargs['endpoint_url'] = endpoint_url
        logger.info(f"Используется DynamoDB endpoint: {endpoint_url}")
    
    # Создаем клиент
    try:
        return boto3.client('dynamodb', **client_kwargs)
    except NoRegionError:
        # В случае ошибки явно указываем регион
        logger.warning(f"Явное указание региона для DynamoDB клиента: {DEFAULT_REGION}")
        return boto3.client('dynamodb', region_name=DEFAULT_REGION, **client_kwargs)

def create_dynamodb_resource(region=None, endpoint_url=None):
    """
    Создает DynamoDB ресурс с правильно настроенным регионом.
    
    Args:
        region (str, optional): AWS регион. По умолчанию используется 
            установленный глобально или DEFAULT_REGION.
        endpoint_url (str, optional): URL конечной точки DynamoDB, 
            например, для локального DynamoDB.
    
    Returns:
        boto3.resource: Ресурс DynamoDB
    """
    # Настройка региона
    setup_aws_region(region)
    
    # Параметры ресурса
    resource_kwargs = {}
    
    # Если указан endpoint_url, добавляем его
    if endpoint_url:
        resource_kwargs['endpoint_url'] = endpoint_url
        logger.info(f"Используется DynamoDB endpoint: {endpoint_url}")
    
    # Создаем ресурс
    try:
        return boto3.resource('dynamodb', **resource_kwargs)
    except NoRegionError:
        # В случае ошибки явно указываем регион
        logger.warning(f"Явное указание региона для DynamoDB ресурса: {DEFAULT_REGION}")
        return boto3.resource('dynamodb', region_name=DEFAULT_REGION, **resource_kwargs)

# Выполняем настройку при импорте модуля
setup_aws_region()