#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Модифицированный скрипт для упаковки и деплоя Telegram бота в AWS Lambda.
Изменение: использует APP_REGION вместо AWS_REGION в переменных окружения.
"""

import argparse
import json
import logging
import os
import shutil
import subprocess
import sys
import tempfile
import uuid
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import boto3
from botocore.exceptions import ClientError

logging.basicConfig(
    level=logging.INFO, 
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def run_command(command: str, cwd: Optional[str] = None) -> Tuple[int, str, str]:
    """
    Выполняет команду и возвращает результат.
    
    Args:
        command: Команда для выполнения
        cwd: Рабочая директория
        
    Returns:
        Tuple[int, str, str]: Код возврата, stdout и stderr
    """
    process = subprocess.Popen(
        command, 
        shell=True, 
        stdout=subprocess.PIPE, 
        stderr=subprocess.PIPE,
        cwd=cwd,
        universal_newlines=True
    )
    stdout, stderr = process.communicate()
    return process.returncode, stdout, stderr

def create_package(output_path: str, requirements_file: str = "requirements-lambda.txt") -> str:
    """
    Создает ZIP-пакет для Lambda.
    
    Args:
        output_path: Путь для сохранения пакета
        requirements_file: Файл с зависимостями
        
    Returns:
        str: Абсолютный путь к созданному пакету
    """
    logger.info("Создание пакета для Lambda...")
    
    # Создаем временную директорию для сборки пакета
    temp_dir = tempfile.mkdtemp()
    logger.info(f"Создана временная директория: {temp_dir}")
    
    try:
        # Создаем структуру директорий
        python_dir = os.path.join(temp_dir, "python")
        os.makedirs(python_dir, exist_ok=True)
        
        # Копируем исходные файлы
        logger.info("Копирование исходных файлов...")
        for file in Path('.').glob('*.py'):
            shutil.copy(file, temp_dir)
        
        # Копируем JSON-файлы (конфигурации, данные)
        for file in Path('.').glob('*.json'):
            shutil.copy(file, temp_dir)
            
        # Устанавливаем зависимости
        logger.info("Установка зависимостей...")
        cmd = f"pip install -r {requirements_file} --target {python_dir} --upgrade"
        logger.info(f"Выполнение команды: {cmd}")
        
        return_code, stdout, stderr = run_command(cmd)
        if return_code != 0:
            logger.error(f"Ошибка при установке зависимостей: {stderr}")
            raise Exception(f"Ошибка при установке зависимостей: {stderr}")
        
        # Создаем ZIP-архив
        logger.info("Создание ZIP-архива...")
        output_path = os.path.abspath(output_path)
        
        # Удаляем существующий файл, если он есть
        if os.path.exists(output_path):
            os.remove(output_path)
        
        # Создаем ZIP-архив
        return_code, stdout, stderr = run_command(f"cd {temp_dir} && zip -r {output_path} .")
        if return_code != 0:
            logger.error(f"Ошибка при создании ZIP-архива: {stderr}")
            raise Exception(f"Ошибка при создании ZIP-архива: {stderr}")
        
        logger.info(f"Пакет создан: {output_path}")
        return output_path
        
    finally:
        # Удаляем временную директорию
        logger.info(f"Удаление временной директории: {temp_dir}")
        shutil.rmtree(temp_dir)

def upload_to_s3(file_path: str, bucket_name: str, s3_key: str) -> None:
    """
    Загружает файл в S3.
    
    Args:
        file_path: Путь к файлу
        bucket_name: Имя бакета
        s3_key: Ключ объекта в S3
    """
    logger.info(f"Загрузка файла в S3: {file_path} -> s3://{bucket_name}/{s3_key}")
    
    # Создаем бакет, если его нет
    s3 = boto3.resource('s3')
    try:
        s3.meta.client.head_bucket(Bucket=bucket_name)
    except ClientError as e:
        error_code = e.response.get('Error', {}).get('Code')
        if error_code == '404':
            # Бакет не существует, создаем его
            logger.info(f"Создание бакета: {bucket_name}")
            region = boto3.session.Session().region_name
            s3.create_bucket(
                Bucket=bucket_name,
                CreateBucketConfiguration={'LocationConstraint': region}
            )
        else:
            raise
    
    # Загружаем файл
    s3.meta.client.upload_file(file_path, bucket_name, s3_key)
    logger.info(f"Файл загружен в S3: s3://{bucket_name}/{s3_key}")

def update_lambda_function(function_name: str, s3_bucket: str, s3_key: str) -> None:
    """
    Обновляет код Lambda-функции.
    
    Args:
        function_name: Имя функции
        s3_bucket: Имя бакета
        s3_key: Ключ объекта в S3
    """
    logger.info(f"Обновление Lambda-функции: {function_name}")
    
    lambda_client = boto3.client('lambda')
    try:
        response = lambda_client.update_function_code(
            FunctionName=function_name,
            S3Bucket=s3_bucket,
            S3Key=s3_key,
            Publish=True
        )
        logger.info(f"Lambda-функция обновлена: {response['FunctionArn']}")
    except ClientError as e:
        logger.error(f"Ошибка при обновлении Lambda-функции: {e}")
        raise

def create_webhook_url(api_id: str, stage: str, region: str, path: str = '') -> str:
    """
    Создает URL для webhook.
    
    Args:
        api_id: ID API Gateway
        stage: Имя стейджа
        region: Регион AWS
        path: Путь (опционально)
        
    Returns:
        str: URL для webhook
    """
    return f"https://{api_id}.execute-api.{region}.amazonaws.com/{stage}/{path}"

def update_webhook_config(webhook_url: str, token: str, max_connections: int = 40) -> None:
    """
    Обновляет настройки webhook для бота.
    
    Args:
        webhook_url: URL для webhook
        token: Токен бота
        max_connections: Максимальное количество соединений
    """
    logger.info(f"Обновление настроек webhook: {webhook_url}")
    
    import requests
    api_url = f"https://api.telegram.org/bot{token}/setWebhook"
    params = {
        'url': webhook_url,
        'max_connections': max_connections
    }
    
    response = requests.post(api_url, params=params)
    if response.status_code == 200 and response.json().get('ok'):
        logger.info("Webhook успешно настроен")
    else:
        logger.error(f"Ошибка при настройке webhook: {response.text}")
        raise Exception(f"Ошибка при настройке webhook: {response.text}")

def update_lambda_environment(function_name: str, variables: Dict[str, str]) -> None:
    """
    Обновляет переменные окружения Lambda-функции.
    
    Args:
        function_name: Имя функции
        variables: Переменные окружения
    """
    logger.info(f"Обновление переменных окружения Lambda-функции: {function_name}")
    
    lambda_client = boto3.client('lambda')
    try:
        # Получаем текущие переменные окружения
        response = lambda_client.get_function_configuration(
            FunctionName=function_name
        )
        current_variables = response.get('Environment', {}).get('Variables', {})
        
        # Обновляем переменные
        updated_variables = {**current_variables, **variables}
        
        # Обновляем конфигурацию функции
        response = lambda_client.update_function_configuration(
            FunctionName=function_name,
            Environment={
                'Variables': updated_variables
            }
        )
        logger.info(f"Переменные окружения обновлены: {list(updated_variables.keys())}")
    except ClientError as e:
        logger.error(f"Ошибка при обновлении переменных окружения: {e}")
        raise

def get_lambda_info(function_name: str) -> Dict:
    """
    Получает информацию о Lambda-функции.
    
    Args:
        function_name: Имя функции
        
    Returns:
        Dict: Информация о функции
    """
    logger.info(f"Получение информации о Lambda-функции: {function_name}")
    
    lambda_client = boto3.client('lambda')
    try:
        response = lambda_client.get_function(
            FunctionName=function_name
        )
        return response
    except ClientError as e:
        if e.response['Error']['Code'] == 'ResourceNotFoundException':
            logger.warning(f"Lambda-функция не найдена: {function_name}")
            return None
        logger.error(f"Ошибка при получении информации о Lambda-функции: {e}")
        raise

def main():
    """Основная функция скрипта."""
    parser = argparse.ArgumentParser(description='Упаковка и деплой Telegram бота в AWS Lambda')
    parser.add_argument('--function-name', type=str, required=True, help='Имя Lambda-функции')
    parser.add_argument('--stage', type=str, default='prod', help='Имя стейджа (по умолчанию: prod)')
    parser.add_argument('--output', type=str, default='lambda-package.zip', help='Путь для сохранения пакета')
    parser.add_argument('--region', type=str, help='Регион AWS (по умолчанию: текущий регион)')
    parser.add_argument('--api-id', type=str, help='ID API Gateway (для обновления webhook)')
    parser.add_argument('--package-only', action='store_true', help='Только создать пакет, без деплоя')
    args = parser.parse_args()
    
    # Устанавливаем регион AWS
    region = args.region or boto3.session.Session().region_name
    
    # Создаем пакет
    package_path = create_package(args.output)
    
    if args.package_only:
        logger.info(f"Пакет создан: {package_path}")
        return
    
    # Получаем необходимые переменные окружения
    telegram_token = os.environ.get('TELEGRAM_BOT_TOKEN')
    openai_api_key = os.environ.get('OPENAI_API_KEY')
    
    if not telegram_token:
        logger.error("Не указана переменная окружения TELEGRAM_BOT_TOKEN")
        sys.exit(1)
        
    if not openai_api_key:
        logger.error("Не указана переменная окружения OPENAI_API_KEY")
        sys.exit(1)
    
    # Формируем имя бакета
    account_id = boto3.client('sts').get_caller_identity().get('Account')
    bucket_name = f"tarot-bot-deployment-{account_id}-{region}-{args.stage}"
    s3_key = f"tarot-bot/lambda-package-{args.stage}.zip"
    
    # Загружаем пакет в S3
    upload_to_s3(package_path, bucket_name, s3_key)
    
    # Получаем информацию о Lambda-функции
    lambda_info = get_lambda_info(args.function_name)
    
    if lambda_info:
        # Обновляем код Lambda-функции
        update_lambda_function(args.function_name, bucket_name, s3_key)
        
        # Обновляем переменные окружения
        update_lambda_environment(args.function_name, {
            'TELEGRAM_BOT_TOKEN': telegram_token,
            'OPENAI_API_KEY': openai_api_key,
            'APP_REGION': region,
            'STAGE': args.stage
        })
    else:
        logger.warning(f"Lambda-функция не найдена: {args.function_name}")
        logger.info("Для создания функции используйте CloudFormation шаблон")
    
    # Обновляем webhook, если указан API ID
    if args.api_id:
        webhook_url = create_webhook_url(args.api_id, args.stage, region, 'webhook')
        update_webhook_config(webhook_url, telegram_token)
        
        # Выводим информацию о деплое
        logger.info(f"Деплой завершен!")
        logger.info(f"Lambda-функция: {args.function_name}")
        logger.info(f"Webhook URL: {webhook_url}")
        logger.info(f"API Gateway: https://{args.api_id}.execute-api.{region}.amazonaws.com/{args.stage}/")
    else:
        logger.info(f"Деплой завершен!")
        logger.info(f"Lambda-функция: {args.function_name}")
        logger.warning("Webhook не обновлен, так как не указан API ID")

if __name__ == '__main__':
    main()