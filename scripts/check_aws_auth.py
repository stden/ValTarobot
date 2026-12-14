#!/usr/bin/env python3
"""
Скрипт для проверки авторизации AWS и диагностики проблем с подключением к DynamoDB.
"""

import os
import boto3
import logging
from dotenv import load_dotenv

# Настройка логирования
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Загружаем переменные окружения
load_dotenv()

def check_aws_credentials():
    """Проверяет настройки учетных данных AWS."""
    logger.info("Проверка учетных данных AWS...")
    
    # Получаем переменные окружения
    access_key = os.getenv('AWS_ACCESS_KEY_ID')
    secret_key = os.getenv('AWS_SECRET_ACCESS_KEY')
    region = os.getenv('AWS_REGION', 'eu-north-1')
    
    # Выводим статус
    logger.info(f"AWS_ACCESS_KEY_ID: {'*' * 10}{access_key[-5:] if access_key else 'не установлен'}")
    logger.info(f"AWS_SECRET_ACCESS_KEY: {'*' * 10}{secret_key[-5:] if secret_key else 'не установлен'}")
    logger.info(f"AWS_REGION: {region}")
    
    if not access_key or not secret_key:
        logger.error("Учетные данные AWS не установлены!")
        return False
    
    return True

def test_dynamodb_connection():
    """Тестирует соединение с DynamoDB."""
    logger.info("Тестирование соединения с DynamoDB...")
    
    try:
        # Создаем клиент DynamoDB
        dynamodb = boto3.client(
            'dynamodb',
            region_name=os.getenv('AWS_REGION', 'eu-north-1'),
            aws_access_key_id=os.getenv('AWS_ACCESS_KEY_ID'),
            aws_secret_access_key=os.getenv('AWS_SECRET_ACCESS_KEY')
        )
        
        # Пробуем получить список таблиц
        response = dynamodb.list_tables()
        logger.info(f"Соединение успешно! Существующие таблицы: {response.get('TableNames', [])}")
        return True
    except boto3.exceptions.NoCredentialsError:
        logger.error("AWS credentials не найдены!")
        return False
    except boto3.exceptions.ClientError as e:
        error_code = e.response['Error']['Code']
        error_message = e.response['Error']['Message']
        logger.error(f"Ошибка AWS: {error_code} - {error_message}")
        
        if error_code == 'UnrecognizedClientException':
            logger.error("Неверный токен безопасности. Проверьте ваши AWS credentials.")
        elif error_code == 'InvalidClientTokenId':
            logger.error("Неверный AWS_ACCESS_KEY_ID.")
        elif error_code == 'SignatureDoesNotMatch':
            logger.error("Неверный AWS_SECRET_ACCESS_KEY.")
        
        return False
    except Exception as e:
        logger.error(f"Неожиданная ошибка: {str(e)}")
        return False

def main():
    """Основная функция."""
    logger.info("Начало диагностики AWS подключения...")
    
    # Проверяем учетные данные
    if not check_aws_credentials():
        return
    
    # Тестируем соединение
    if test_dynamodb_connection():
        logger.info("Все проверки прошли успешно!")
    else:
        logger.error("Проверки завершились с ошибками.")

if __name__ == '__main__':
    main()
