#!/usr/bin/env python3
"""
Скрипт для обновления кода Lambda-функции административного интерфейса.
"""
import argparse
import logging
import os
import boto3
from botocore.exceptions import ClientError
from deploy_admin_lambda import create_package, upload_to_s3, update_lambda_function

# Настройка логирования
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)
logger = logging.getLogger(__name__)

def main():
    """Основная функция скрипта."""
    parser = argparse.ArgumentParser(description='Обновление кода Lambda-функции административного интерфейса')
    parser.add_argument('--stage', default='dev', help='Стадия деплоя (dev, test, prod)')
    parser.add_argument('--output', default='admin_lambda.zip', help='Имя выходного ZIP-файла')
    parser.add_argument('--requirements', default='requirements-admin-lambda.txt', help='Имя файла с зависимостями')
    
    args = parser.parse_args()
    
    # Создаем пакет
    create_package(args.output, args.requirements)
    
    # Определяем имена ресурсов AWS
    region = boto3.session.Session().region_name
    account_id = boto3.client('sts').get_caller_identity()['Account']
    bucket_name = f"tarot-bot-deployment-{account_id}-{region}-{args.stage}"
    s3_key = f"tarot-bot-admin/admin-lambda-{args.stage}.zip"
    function_name = f"tarot-bot-admin-{args.stage}"
    
    # Загружаем пакет в S3
    if not upload_to_s3(args.output, bucket_name, s3_key):
        logger.error("Не удалось загрузить пакет в S3")
        return False
    
    # Обновляем код Lambda-функции
    if not update_lambda_function(function_name, bucket_name, s3_key):
        logger.error("Не удалось обновить код Lambda-функции")
        return False
    
    logger.info(f"Код Lambda-функции {function_name} успешно обновлен")
    return True

if __name__ == "__main__":
    main()