#!/usr/bin/env python3
"""
Тестирование работы с boto3 клиентом
"""
import logging

import boto3

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def get_aws_account_id():
    """Получает ID аккаунта AWS"""
    try:
        sts_client = boto3.client('sts')
        response = sts_client.get_caller_identity()
        account_id = response.get('Account')
        logger.info(f"Получен AWS Account ID: {account_id}")
        return account_id
    except Exception as e:
        logger.error(f"Ошибка при получении AWS Account ID: {e}")
        return None

def list_s3_buckets():
    """Получает список S3 бакетов"""
    try:
        s3_client = boto3.client('s3')
        response = s3_client.list_buckets()
        buckets = [bucket['Name'] for bucket in response['Buckets']]
        logger.info(f"Список S3 бакетов: {buckets}")
        return buckets
    except Exception as e:
        logger.error(f"Ошибка при получении списка S3 бакетов: {e}")
        return []

def main():
    """Основная функция"""
    account_id = get_aws_account_id()
    if account_id:
        logger.info(f"AWS Account ID: {account_id}")
    else:
        logger.error("Не удалось получить AWS Account ID")
    
    buckets = list_s3_buckets()
    logger.info(f"Найдено {len(buckets)} бакетов")
    
if __name__ == "__main__":
    main()