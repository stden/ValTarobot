#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Скрипт для развертывания обновленной Lambda-функции и настройки webhook.
Данный скрипт выполняет полный процесс деплоя, включая:
1. Создание CloudFormation стека с API Gateway и Lambda
2. Создание пакета Lambda
3. Загрузку пакета в S3
4. Обновление кода Lambda
5. Настройку webhook для Telegram бота
"""

import argparse
import json
import logging
import os
import time
import subprocess
import sys
from typing import Dict, Optional

import boto3
from botocore.exceptions import ClientError

logging.basicConfig(
    level=logging.INFO, 
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def run_command(command: str, cwd: Optional[str] = None) -> int:
    """
    Выполняет команду и выводит результат.
    
    Args:
        command: Команда для выполнения
        cwd: Рабочая директория
        
    Returns:
        int: Код возврата
    """
    logger.info(f"Выполнение команды: {command}")
    process = subprocess.Popen(
        command, 
        shell=True, 
        stdout=subprocess.PIPE, 
        stderr=subprocess.PIPE,
        cwd=cwd,
        universal_newlines=True
    )
    
    # Выводим вывод в реальном времени
    for stdout_line in iter(process.stdout.readline, ""):
        if stdout_line:
            print(stdout_line.strip())
    
    # Получаем код возврата
    process.wait()
    return process.returncode

def create_s3_bucket(bucket_name: str, region: str) -> bool:
    """
    Создает S3 бакет, если он не существует.
    
    Args:
        bucket_name: Имя бакета
        region: Регион AWS
        
    Returns:
        bool: True, если бакет создан или уже существует, иначе False
    """
    logger.info(f"Проверка существования бакета: {bucket_name}")
    s3 = boto3.client('s3')
    
    try:
        s3.head_bucket(Bucket=bucket_name)
        logger.info(f"Бакет {bucket_name} уже существует")
        return True
    except ClientError as e:
        error_code = e.response.get('Error', {}).get('Code')
        if error_code == '404':
            logger.info(f"Создание бакета: {bucket_name}")
            try:
                if region == 'us-east-1':
                    s3.create_bucket(Bucket=bucket_name)
                else:
                    s3.create_bucket(
                        Bucket=bucket_name,
                        CreateBucketConfiguration={'LocationConstraint': region}
                    )
                logger.info(f"Бакет {bucket_name} успешно создан")
                return True
            except Exception as e:
                logger.error(f"Ошибка создания бакета: {e}")
                return False
        else:
            logger.error(f"Ошибка при проверке бакета: {e}")
            return False

def check_cloudformation_stack(stack_name: str) -> str:
    """
    Проверяет статус стека CloudFormation.
    
    Args:
        stack_name: Имя стека
        
    Returns:
        str: Статус стека или пустая строка, если стек не существует
    """
    logger.info(f"Проверка статуса стека: {stack_name}")
    cf = boto3.client('cloudformation')
    
    try:
        response = cf.describe_stacks(StackName=stack_name)
        status = response['Stacks'][0]['StackStatus']
        logger.info(f"Статус стека {stack_name}: {status}")
        return status
    except ClientError as e:
        error_message = str(e)
        if 'does not exist' in error_message:
            logger.info(f"Стек {stack_name} не существует")
            return ""
        else:
            logger.error(f"Ошибка при проверке стека: {e}")
            return "ERROR"

def create_cloudformation_stack(stack_name: str, template_file: str, parameters: Dict[str, str]) -> bool:
    """
    Создает стек CloudFormation.
    
    Args:
        stack_name: Имя стека
        template_file: Путь к файлу шаблона
        parameters: Параметры для шаблона
        
    Returns:
        bool: True, если стек создан успешно, иначе False
    """
    logger.info(f"Создание стека CloudFormation: {stack_name}")
    
    # Проверка статуса стека
    status = check_cloudformation_stack(stack_name)
    
    # Если стек уже существует, удаляем его
    if status and status != "":
        if status.endswith('_COMPLETE') and not status.startswith('DELETE'):
            logger.info(f"Стек {stack_name} уже существует, удаляем...")
            cf = boto3.client('cloudformation')
            cf.delete_stack(StackName=stack_name)
            
            # Ожидаем удаления стека
            logger.info(f"Ожидание удаления стека {stack_name}...")
            waiter = cf.get_waiter('stack_delete_complete')
            try:
                waiter.wait(StackName=stack_name)
            except Exception as e:
                logger.error(f"Ошибка при ожидании удаления стека: {e}")
                return False
    
    # Формируем параметры для CloudFormation
    cf_parameters = []
    for key, value in parameters.items():
        cf_parameters.append({
            'ParameterKey': key,
            'ParameterValue': value
        })
    
    # Создаем стек
    logger.info(f"Создание стека {stack_name}...")
    cf = boto3.client('cloudformation')
    
    try:
        with open(template_file, 'r') as f:
            template_body = f.read()
            
        cf.create_stack(
            StackName=stack_name,
            TemplateBody=template_body,
            Parameters=cf_parameters,
            Capabilities=['CAPABILITY_IAM']
        )
        
        # Ожидаем создания стека
        logger.info(f"Ожидание создания стека {stack_name}...")
        waiter = cf.get_waiter('stack_create_complete')
        waiter.wait(StackName=stack_name)
        
        logger.info(f"Стек {stack_name} успешно создан")
        return True
    except Exception as e:
        logger.error(f"Ошибка при создании стека: {e}")
        return False

def get_stack_outputs(stack_name: str) -> Dict[str, str]:
    """
    Получает выходные данные стека CloudFormation.
    
    Args:
        stack_name: Имя стека
        
    Returns:
        Dict[str, str]: Словарь с выходными данными
    """
    logger.info(f"Получение выходных данных стека: {stack_name}")
    cf = boto3.client('cloudformation')
    
    try:
        response = cf.describe_stacks(StackName=stack_name)
        outputs = {}
        
        for output in response['Stacks'][0]['Outputs']:
            outputs[output['OutputKey']] = output['OutputValue']
            
        logger.info(f"Выходные данные стека {stack_name}: {outputs}")
        return outputs
    except ClientError as e:
        logger.error(f"Ошибка при получении выходных данных стека: {e}")
        return {}

def create_package_and_upload(package_file: str, s3_bucket: str, s3_key: str) -> bool:
    """
    Создает пакет Lambda и загружает его в S3.
    
    Args:
        package_file: Имя файла пакета
        s3_bucket: Имя бакета
        s3_key: Ключ объекта в S3
        
    Returns:
        bool: True, если пакет создан и загружен успешно, иначе False
    """
    logger.info(f"Создание пакета Lambda: {package_file}")
    
    # Используем модифицированный скрипт для создания пакета
    result = run_command(f"python deploy_lambda_fixed.py --function-name dummy --package-only --output {package_file}")
    if result != 0:
        logger.error("Ошибка при создании пакета Lambda")
        return False
    
    # Загружаем пакет в S3
    logger.info(f"Загрузка пакета в S3: s3://{s3_bucket}/{s3_key}")
    s3 = boto3.client('s3')
    
    try:
        s3.upload_file(package_file, s3_bucket, s3_key)
        logger.info(f"Пакет успешно загружен в S3")
        return True
    except Exception as e:
        logger.error(f"Ошибка при загрузке пакета в S3: {e}")
        return False

def update_lambda_function(function_name: str, s3_bucket: str, s3_key: str) -> bool:
    """
    Обновляет код Lambda-функции.
    
    Args:
        function_name: Имя функции
        s3_bucket: Имя бакета
        s3_key: Ключ объекта в S3
        
    Returns:
        bool: True, если код обновлен успешно, иначе False
    """
    logger.info(f"Обновление кода Lambda-функции: {function_name}")
    
    # Проверяем существование функции
    lambda_client = boto3.client('lambda')
    try:
        lambda_client.get_function(FunctionName=function_name)
    except ClientError as e:
        if e.response['Error']['Code'] == 'ResourceNotFoundException':
            logger.error(f"Lambda-функция {function_name} не существует")
            return False
        else:
            logger.error(f"Ошибка при проверке Lambda-функции: {e}")
            return False
    
    # Обновляем код функции
    try:
        response = lambda_client.update_function_code(
            FunctionName=function_name,
            S3Bucket=s3_bucket,
            S3Key=s3_key,
            Publish=True
        )
        logger.info(f"Код Lambda-функции успешно обновлен, версия: {response['Version']}")
        return True
    except Exception as e:
        logger.error(f"Ошибка при обновлении кода Lambda-функции: {e}")
        return False

def setup_webhook(webhook_url: str, token: str) -> bool:
    """
    Настраивает webhook для Telegram бота.
    
    Args:
        webhook_url: URL для webhook
        token: Токен бота
        
    Returns:
        bool: True, если webhook настроен успешно, иначе False
    """
    logger.info(f"Настройка webhook для Telegram бота: {webhook_url}")
    
    import requests
    api_url = f"https://api.telegram.org/bot{token}/setWebhook"
    params = {
        'url': webhook_url,
        'max_connections': 40
    }
    
    try:
        response = requests.post(api_url, params=params)
        response_json = response.json()
        
        if response.status_code == 200 and response_json.get('ok'):
            logger.info(f"Webhook успешно настроен: {response_json}")
            return True
        else:
            logger.error(f"Ошибка при настройке webhook: {response_json}")
            return False
    except Exception as e:
        logger.error(f"Ошибка при настройке webhook: {e}")
        return False

def main():
    """Основная функция скрипта."""
    parser = argparse.ArgumentParser(description='Деплой бота в AWS Lambda с настройкой webhook')
    parser.add_argument('--stage', type=str, default='prod', help='Имя стейджа (по умолчанию: prod)')
    parser.add_argument('--region', type=str, help='Регион AWS (по умолчанию: текущий регион)')
    parser.add_argument('--wait', type=int, default=30, help='Время ожидания (в секундах) между шагами (по умолчанию: 30)')
    args = parser.parse_args()
    
    # Получаем ключевые переменные
    stage = args.stage
    region = args.region or boto3.session.Session().region_name
    wait_time = args.wait
    
    # Проверяем наличие переменных окружения
    telegram_token = os.environ.get('TELEGRAM_BOT_TOKEN')
    openai_api_key = os.environ.get('OPENAI_API_KEY')
    
    if not telegram_token:
        logger.error("Не задана переменная окружения TELEGRAM_BOT_TOKEN")
        sys.exit(1)
        
    if not openai_api_key:
        logger.error("Не задана переменная окружения OPENAI_API_KEY")
        sys.exit(1)
    
    # Формируем имена ресурсов
    sts_client = boto3.client('sts')
    account_id = sts_client.get_caller_identity().get('Account')
    stack_name = f"tarot-bot-stack-app-only-{stage}"
    bucket_name = f"tarot-bot-deployment-{account_id}-{region}-{stage}"
    function_name = f"tarot-bot-lambda-{stage}"
    package_file = f"lambda-package-{stage}.zip"
    s3_key = f"tarot-bot/{package_file}"
    
    # Шаг 1: Создаем S3 бакет
    logger.info("Шаг 1: Создание S3 бакета")
    if not create_s3_bucket(bucket_name, region):
        logger.error("Не удалось создать S3 бакет")
        sys.exit(1)
    
    logger.info(f"Ожидание {wait_time} секунд...")
    time.sleep(wait_time)
    
    # Шаг 2: Создаем стек CloudFormation
    logger.info("Шаг 2: Создание стека CloudFormation")
    parameters = {
        'StageName': stage,
        'BotToken': telegram_token,
        'OpenAIKey': openai_api_key
    }
    
    if not create_cloudformation_stack(stack_name, 'cloudformation-template-app-only.yaml', parameters):
        logger.error("Не удалось создать стек CloudFormation")
        sys.exit(1)
    
    logger.info(f"Ожидание {wait_time} секунд...")
    time.sleep(wait_time)
    
    # Шаг 3: Получаем выходные данные стека
    logger.info("Шаг 3: Получение выходных данных стека")
    outputs = get_stack_outputs(stack_name)
    
    if not outputs:
        logger.error("Не удалось получить выходные данные стека")
        sys.exit(1)
    
    lambda_function_name = outputs.get('LambdaFunctionName')
    api_gateway_id = outputs.get('ApiGatewayId')
    webhook_url = outputs.get('WebhookUrl')
    
    if not lambda_function_name or not api_gateway_id or not webhook_url:
        logger.error("Не удалось получить необходимые выходные данные стека")
        sys.exit(1)
    
    logger.info(f"Lambda функция: {lambda_function_name}")
    logger.info(f"API Gateway ID: {api_gateway_id}")
    logger.info(f"Webhook URL: {webhook_url}")
    
    logger.info(f"Ожидание {wait_time} секунд...")
    time.sleep(wait_time)
    
    # Шаг 4: Создаем и загружаем пакет Lambda
    logger.info("Шаг 4: Создание и загрузка пакета Lambda")
    if not create_package_and_upload(package_file, bucket_name, s3_key):
        logger.error("Не удалось создать и загрузить пакет Lambda")
        sys.exit(1)
    
    logger.info(f"Ожидание {wait_time} секунд...")
    time.sleep(wait_time)
    
    # Шаг 5: Обновляем код Lambda-функции
    logger.info("Шаг 5: Обновление кода Lambda-функции")
    if not update_lambda_function(lambda_function_name, bucket_name, s3_key):
        logger.error("Не удалось обновить код Lambda-функции")
        sys.exit(1)
    
    logger.info(f"Ожидание {wait_time} секунд...")
    time.sleep(wait_time)
    
    # Шаг 6: Настраиваем webhook
    logger.info("Шаг 6: Настройка webhook")
    if not setup_webhook(webhook_url, telegram_token):
        logger.error("Не удалось настроить webhook")
        sys.exit(1)
    
    # Выводим информацию об успешном деплое
    logger.info("Деплой успешно завершен!")
    logger.info(f"Lambda функция: {lambda_function_name}")
    logger.info(f"API Gateway ID: {api_gateway_id}")
    logger.info(f"Webhook URL: {webhook_url}")
    logger.info(f"Проверочный URL: https://{api_gateway_id}.execute-api.{region}.amazonaws.com/{stage}/")

if __name__ == '__main__':
    main()