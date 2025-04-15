#!/usr/bin/env python3
"""
Скрипт для упаковки и развертывания Telegram-бота в AWS Lambda.
"""
import argparse
import boto3
import json
import logging
import os
import shutil
import subprocess
import sys
import tempfile
import time

# Настройка логирования
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Список файлов и директорий, которые нужно исключить из пакета Lambda
EXCLUDE_LIST = [
    "__pycache__",
    "*.pyc",
    "*.log",
    "*.lock",
    "tests/",
    "deployment/",
    "setup_webhook.py",
    "deploy_to_lambda.py",
    "run_*.py",
    "*.sh",
    "start_*.py",
    "setup.py",
    "venv/",
    ".venv/",
    ".git/",
    ".github/",
    ".pytest_cache/",
    "cloudformation-template.yaml"
]

def run_command(command, cwd=None):
    """Выполняет команду и возвращает результат."""
    logger.info(f"Выполнение команды: {command}")
    try:
        result = subprocess.run(
            command,
            shell=True,
            cwd=cwd,
            check=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )
        return result.stdout.strip()
    except subprocess.CalledProcessError as e:
        logger.error(f"Ошибка при выполнении команды: {e}")
        logger.error(f"STDOUT: {e.stdout}")
        logger.error(f"STDERR: {e.stderr}")
        raise

def create_package(output_path, requirements_file="requirements.txt"):
    """Создает ZIP-пакет для Lambda."""
    logger.info("Создание пакета для Lambda...")
    
    # Создаем временную директорию
    with tempfile.TemporaryDirectory() as temp_dir:
        logger.info(f"Создана временная директория: {temp_dir}")
        
        # Копируем исходные файлы во временную директорию
        logger.info("Копирование исходных файлов...")
        for item in os.listdir("."):
            # Пропускаем файлы и директории из списка исключений
            if any(item.endswith(exclude) or item == exclude for exclude in EXCLUDE_LIST):
                logger.info(f"Пропуск {item}")
                continue
            
            src_path = os.path.join(".", item)
            dst_path = os.path.join(temp_dir, item)
            
            if os.path.isdir(src_path):
                shutil.copytree(src_path, dst_path, ignore=shutil.ignore_patterns(*EXCLUDE_LIST))
            else:
                shutil.copy2(src_path, dst_path)
        
        # Устанавливаем зависимости во временную директорию
        logger.info("Установка зависимостей...")
        os.makedirs(os.path.join(temp_dir, "python"), exist_ok=True)
        
        pip_command = f"pip install -r {requirements_file} --target {os.path.join(temp_dir, 'python')} --upgrade"
        run_command(pip_command)
        
        # Создаем ZIP-архив
        logger.info(f"Создание ZIP-архива: {output_path}")
        shutil.make_archive(
            os.path.splitext(output_path)[0],
            "zip",
            temp_dir
        )
        
        logger.info(f"Пакет создан: {output_path}")
        return output_path

def upload_to_s3(file_path, bucket_name, s3_key):
    """Загружает файл в S3."""
    logger.info(f"Загрузка файла {file_path} в S3 бакет {bucket_name} с ключом {s3_key}...")
    
    s3 = boto3.client("s3")
    s3.upload_file(file_path, bucket_name, s3_key)
    
    logger.info("Файл успешно загружен в S3")
    return f"s3://{bucket_name}/{s3_key}"

def update_lambda_function(function_name, s3_bucket, s3_key):
    """Обновляет код Lambda-функции."""
    logger.info(f"Обновление Lambda-функции {function_name}...")
    
    lambda_client = boto3.client("lambda")
    response = lambda_client.update_function_code(
        FunctionName=function_name,
        S3Bucket=s3_bucket,
        S3Key=s3_key,
        Publish=True
    )
    
    logger.info(f"Lambda-функция обновлена. Версия: {response['Version']}")
    return response

def setup_webhook(function_name, stage_name):
    """Настраивает вебхук для Telegram-бота."""
    logger.info("Настройка вебхука для Telegram-бота...")
    
    # Получаем URL для вебхука
    api_client = boto3.client("apigateway")
    
    # Ищем API Gateway, связанный с Lambda-функцией
    apis = api_client.get_rest_apis()
    api_id = None
    
    for api in apis["items"]:
        if function_name.lower() in api["name"].lower():
            api_id = api["id"]
            break
    
    if not api_id:
        logger.error("API Gateway не найден")
        return False
    
    # Формируем URL для вебхука
    region = boto3.session.Session().region_name
    webhook_url = f"https://{api_id}.execute-api.{region}.amazonaws.com/{stage_name}/webhook"
    
    logger.info(f"URL для вебхука: {webhook_url}")
    
    # Получаем токен бота из SSM Parameter Store
    ssm_client = boto3.client("ssm")
    try:
        bot_token_param = ssm_client.get_parameter(
            Name=f"/tarot-bot/{stage_name}/telegram-bot-token",
            WithDecryption=True
        )
        bot_token = bot_token_param["Parameter"]["Value"]
    except Exception as e:
        logger.error(f"Ошибка при получении токена бота: {e}")
        return False
    
    # Устанавливаем вебхук
    webhook_setup_command = f"python setup_webhook.py --set {webhook_url} --allowed-updates message callback_query"
    
    # Устанавливаем переменную окружения с токеном бота для запуска скрипта
    os.environ["TELEGRAM_BOT_TOKEN"] = bot_token
    
    try:
        run_command(webhook_setup_command)
        logger.info("Вебхук успешно установлен")
        return True
    except Exception as e:
        logger.error(f"Ошибка при установке вебхука: {e}")
        return False

def main():
    """Основная функция скрипта."""
    parser = argparse.ArgumentParser(description="Скрипт для упаковки и развертывания бота в AWS Lambda")
    
    parser.add_argument("--function-name", required=True, help="Имя Lambda-функции")
    parser.add_argument("--bucket", required=True, help="S3 бакет для загрузки пакета")
    parser.add_argument("--stage", default="prod", help="Имя стейджа (dev, test, prod)")
    parser.add_argument("--skip-package", action="store_true", help="Пропустить создание пакета")
    parser.add_argument("--skip-upload", action="store_true", help="Пропустить загрузку в S3")
    parser.add_argument("--skip-update", action="store_true", help="Пропустить обновление Lambda")
    parser.add_argument("--skip-webhook", action="store_true", help="Пропустить настройку вебхука")
    parser.add_argument("--output", default="lambda_package.zip", help="Путь для сохранения пакета")
    parser.add_argument("--requirements", default="requirements.txt", help="Файл с зависимостями")
    
    args = parser.parse_args()
    
    # Генерируем ключ S3 на основе имени функции и времени
    s3_key = f"{args.function_name}/{args.function_name}_{int(time.time())}.zip"
    
    # Выполняем шаги развертывания
    try:
        package_path = None
        
        if not args.skip_package:
            package_path = create_package(args.output, args.requirements)
        else:
            logger.info("Пропуск создания пакета")
            package_path = args.output
        
        if not args.skip_upload:
            s3_url = upload_to_s3(package_path, args.bucket, s3_key)
        else:
            logger.info("Пропуск загрузки в S3")
        
        if not args.skip_update:
            update_response = update_lambda_function(args.function_name, args.bucket, s3_key)
        else:
            logger.info("Пропуск обновления Lambda")
        
        if not args.skip_webhook:
            webhook_success = setup_webhook(args.function_name, args.stage)
            if not webhook_success:
                logger.warning("Не удалось настроить вебхук")
        else:
            logger.info("Пропуск настройки вебхука")
        
        logger.info("Развертывание успешно завершено")
        return 0
    except Exception as e:
        logger.error(f"Ошибка при развертывании: {e}")
        return 1

if __name__ == "__main__":
    sys.exit(main())