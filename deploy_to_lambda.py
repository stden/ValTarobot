#!/usr/bin/env python3
"""
Скрипт для упаковки и деплоя Telegram бота в AWS Lambda.
"""
import argparse
import logging
import os
import shutil
import subprocess
import sys
import tempfile
import boto3
from botocore.exceptions import ClientError

# Настройка логирования
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)
logger = logging.getLogger(__name__)

def run_command(command, cwd=None):
    """Выполняет команду и возвращает результат."""
    logger.info(f"Выполнение команды: {command}")
    try:
        result = subprocess.run(
            command,
            cwd=cwd,
            shell=True,
            check=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )
        if result.stdout:
            logger.info(result.stdout)
        return result.stdout
    except subprocess.CalledProcessError as e:
        logger.error(f"Ошибка при выполнении команды: {e}")
        if e.stderr:
            logger.error(e.stderr)
        if e.stdout:
            logger.info(e.stdout)
        raise

def create_package(output_path, requirements_file="requirements-lambda.txt"):
    """Создает ZIP-пакет для Lambda."""
    logger.info("Создание пакета для Lambda...")
    
    # Создаем временную директорию
    temp_dir = tempfile.mkdtemp()
    logger.info(f"Создана временная директория: {temp_dir}")
    
    try:
        # Копируем исходные файлы
        logger.info("Копирование исходных файлов...")
        
        # Создадим вложенную директорию python для библиотек
        python_dir = os.path.join(temp_dir, "python")
        os.makedirs(python_dir, exist_ok=True)
        
        # Список файлов для копирования
        files_to_copy = [
            "lambda_function.py",
            "bot.py",
            "handlers.py",
            "complex_reading_handler.py",
            "dynamo_models.py",
            "dynamo_handlers.py",
            "dynamo_bot_texts.py",
            "dynamo_tarot_data.py",
            "gpt_handler.py",
            "config.py",
            "default_bot_texts.json",
            "tarot_cards.json",
        ]
        
        # Копируем файлы
        for file in files_to_copy:
            if os.path.exists(file):
                shutil.copy2(file, temp_dir)
            else:
                logger.warning(f"Файл {file} не найден, пропускаем")
        
        # Устанавливаем зависимости
        logger.info("Установка зависимостей...")
        run_command(f"pip install -r {requirements_file} --target {python_dir} --upgrade")
        
        # Удаляем лишние файлы и каталоги для уменьшения размера пакета
        logger.info("Очистка ненужных файлов...")
        for root, dirs, files in os.walk(python_dir):
            for d in dirs:
                if d in ['__pycache__', 'tests', 'test', 'docs', 'examples']:
                    dir_path = os.path.join(root, d)
                    logger.debug(f"Удаление директории: {dir_path}")
                    shutil.rmtree(dir_path, ignore_errors=True)
            
            for f in files:
                if f.endswith(('.pyc', '.pyo', '.pyd', '.so', '.c', '.h', '.cpp')):
                    file_path = os.path.join(root, f)
                    logger.debug(f"Удаление файла: {file_path}")
                    os.remove(file_path)
        
        # Создаем ZIP-архив
        logger.info(f"Создание ZIP-архива: {output_path}")
        shutil.make_archive(output_path.rstrip('.zip'), 'zip', temp_dir)
        
        logger.info(f"Пакет успешно создан: {output_path}")
        
    finally:
        # Очищаем временную директорию
        logger.info(f"Очистка временной директории: {temp_dir}")
        shutil.rmtree(temp_dir)

def upload_to_s3(file_path, bucket_name, s3_key):
    """Загружает файл в S3."""
    logger.info(f"Загрузка файла {file_path} в S3: {bucket_name}/{s3_key}")
    s3 = boto3.client('s3')
    try:
        s3.upload_file(file_path, bucket_name, s3_key)
        logger.info("Файл успешно загружен в S3")
        return True
    except ClientError as e:
        logger.error(f"Ошибка при загрузке файла в S3: {e}")
        return False

def update_lambda_function(function_name, s3_bucket, s3_key):
    """Обновляет код Lambda-функции."""
    logger.info(f"Обновление кода Lambda-функции: {function_name}")
    lambda_client = boto3.client('lambda')
    try:
        response = lambda_client.update_function_code(
            FunctionName=function_name,
            S3Bucket=s3_bucket,
            S3Key=s3_key,
            Publish=True
        )
        logger.info(f"Lambda-функция успешно обновлена: {response['FunctionName']} (версия {response['Version']})")
        return response['Version']
    except ClientError as e:
        logger.error(f"Ошибка при обновлении Lambda-функции: {e}")
        return None

def create_webhook_url(api_id, stage, region, path=''):
    """Создает URL для webhook."""
    webhook_url = f"https://{api_id}.execute-api.{region}.amazonaws.com/{stage}"
    if path:
        if not path.startswith('/'):
            path = f"/{path}"
        webhook_url = f"{webhook_url}{path}"
    return webhook_url

def update_webhook_config(webhook_url, token, max_connections=40):
    """Обновляет настройки webhook для бота."""
    logger.info(f"Обновление настроек webhook для бота: {webhook_url}")
    
    import requests
    import json
    
    # Формируем URL для установки webhook
    api_url = f"https://api.telegram.org/bot{token}/setWebhook"
    
    # Параметры запроса
    params = {
        'url': webhook_url,
        'max_connections': max_connections,
        'allowed_updates': json.dumps(['message', 'callback_query']),
    }
    
    try:
        response = requests.post(api_url, params=params)
        result = response.json()
        
        if result.get('ok'):
            logger.info(f"Webhook успешно установлен: {result.get('description')}")
            return True
        else:
            logger.error(f"Ошибка при установке webhook: {result.get('description')}")
            return False
    except Exception as e:
        logger.error(f"Ошибка при обновлении webhook: {e}")
        return False

def update_lambda_environment(function_name, variables):
    """Обновляет переменные окружения Lambda-функции."""
    logger.info(f"Обновление переменных окружения для Lambda-функции: {function_name}")
    lambda_client = boto3.client('lambda')
    try:
        response = lambda_client.update_function_configuration(
            FunctionName=function_name,
            Environment={
                'Variables': variables
            }
        )
        logger.info(f"Переменные окружения успешно обновлены")
        return True
    except ClientError as e:
        logger.error(f"Ошибка при обновлении переменных окружения: {e}")
        return False

def get_lambda_info(function_name):
    """Получает информацию о Lambda-функции."""
    logger.info(f"Получение информации о Lambda-функции: {function_name}")
    lambda_client = boto3.client('lambda')
    try:
        response = lambda_client.get_function(
            FunctionName=function_name
        )
        return response
    except ClientError as e:
        logger.error(f"Ошибка при получении информации о Lambda-функции: {e}")
        return None

def main():
    """Основная функция скрипта."""
    parser = argparse.ArgumentParser(description='Деплой Telegram бота в AWS Lambda')
    parser.add_argument('--function-name', required=True, help='Имя Lambda-функции')
    parser.add_argument('--stage', default='prod', help='Стадия деплоя (dev, test, prod)')
    parser.add_argument('--region', help='AWS регион')
    parser.add_argument('--api-id', help='ID API Gateway')
    parser.add_argument('--package-only', action='store_true', help='Только создать пакет без деплоя')
    parser.add_argument('--output', default='lambda_package.zip', help='Имя выходного ZIP-файла')
    parser.add_argument('--requirements', default='requirements-lambda.txt', help='Имя файла с зависимостями')
    parser.add_argument('--webhook-path', default='', help='Путь для webhook (после стадии)')
    parser.add_argument('--bucket', help='Имя S3 бакета для загрузки пакета')
    parser.add_argument('--key', help='Ключ S3 для загрузки пакета')
    
    args = parser.parse_args()
    
    # Создаем пакет
    create_package(args.output, args.requirements)
    
    if args.package_only:
        logger.info("Пакет создан. Деплой пропущен из-за флага --package-only")
        return
    
    # Регион AWS
    region = args.region or boto3.session.Session().region_name
    if not region:
        logger.error("Не удалось определить регион AWS. Укажите его явно с помощью --region")
        sys.exit(1)
    
    # Получаем информацию о Лямбда-функции
    lambda_info = get_lambda_info(args.function_name)
    if not lambda_info:
        logger.error(f"Функция {args.function_name} не найдена")
        sys.exit(1)
    
    # ID аккаунта AWS
    account_id = boto3.client('sts').get_caller_identity()['Account']
    
    # Имя бакета S3
    bucket_name = args.bucket or f"tarot-bot-deployment-{account_id}-{region}-{args.stage}"
    
    # Ключ в S3
    s3_key = args.key or f"tarot-bot/lambda-package-{args.stage}.zip"
    
    # Проверяем и создаем бакет, если он не существует
    s3 = boto3.client('s3')
    try:
        s3.head_bucket(Bucket=bucket_name)
        logger.info(f"Бакет S3 {bucket_name} уже существует")
    except ClientError as e:
        if e.response['Error']['Code'] == '404':
            logger.info(f"Создание бакета S3: {bucket_name}")
            location_constraint = {'LocationConstraint': region}
            s3.create_bucket(
                Bucket=bucket_name,
                CreateBucketConfiguration=location_constraint
            )
        else:
            logger.error(f"Ошибка при проверке бакета S3: {e}")
            sys.exit(1)
    
    # Загружаем пакет в S3
    if not upload_to_s3(args.output, bucket_name, s3_key):
        logger.error("Не удалось загрузить пакет в S3")
        sys.exit(1)
    
    # Обновляем код Lambda-функции
    new_version = update_lambda_function(args.function_name, bucket_name, s3_key)
    if not new_version:
        logger.error("Не удалось обновить код Lambda-функции")
        sys.exit(1)
    
    # Если указан ID API Gateway, обновляем webhook
    webhook_url = None
    if args.api_id:
        # Получаем токен бота из переменных окружения Lambda
        env_vars = lambda_info.get('Configuration', {}).get('Environment', {}).get('Variables', {})
        token = env_vars.get('TELEGRAM_BOT_TOKEN')
        
        if not token:
            logger.error("Не найден токен бота в переменных окружения Lambda")
            sys.exit(1)
        
        # Создаем URL для webhook
        webhook_url = create_webhook_url(args.api_id, args.stage, region, args.webhook_path)
        
        # Обновляем настройки webhook
        if not update_webhook_config(webhook_url, token):
            logger.error("Не удалось обновить настройки webhook")
            sys.exit(1)
    
    logger.info(f"Деплой успешно завершен!")
    logger.info(f"Функция: {args.function_name}")
    logger.info(f"Версия: {new_version}")
    
    if webhook_url:
        logger.info(f"Webhook URL: {webhook_url}")

if __name__ == "__main__":
    main()