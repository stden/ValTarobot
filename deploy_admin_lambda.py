#!/usr/bin/env python3
"""
Скрипт для упаковки и развертывания административного интерфейса Tarot Bot в AWS Lambda.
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

def create_package(output_path, requirements_file="requirements-admin-lambda.txt"):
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
            "admin_lambda.py",
            "main_web.py",
            "app.py",
            "dynamo_bot_texts.py",
            "dynamo_models.py",
            "dynamo_tarot_data.py",
            "config.py",
            "default_bot_texts.json",
        ]
        
        # Директории для копирования
        dirs_to_copy = [
            "static",
            "templates",
        ]
        
        # Копируем файлы
        for file in files_to_copy:
            if os.path.exists(file):
                shutil.copy2(file, temp_dir)
            else:
                logger.warning(f"Файл {file} не найден, пропускаем")
        
        # Копируем директории
        for directory in dirs_to_copy:
            if os.path.exists(directory):
                shutil.copytree(directory, os.path.join(temp_dir, directory))
            else:
                logger.warning(f"Директория {directory} не найдена, пропускаем")
        
        # Устанавливаем зависимости
        logger.info("Установка зависимостей...")
        run_command(f"pip install -r {requirements_file} --target {python_dir} --upgrade")
        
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
        return True
    except ClientError as e:
        logger.error(f"Ошибка при обновлении Lambda-функции: {e}")
        return False

def create_admin_stack(stack_name, template_file, parameters):
    """Создает или обновляет CloudFormation стек."""
    logger.info(f"Создание/обновление CloudFormation стека: {stack_name}")
    cf = boto3.client('cloudformation')
    
    # Проверяем существование стека
    try:
        cf.describe_stacks(StackName=stack_name)
        stack_exists = True
    except ClientError:
        stack_exists = False
    
    # Формируем параметры для CloudFormation
    cf_parameters = []
    for key, value in parameters.items():
        cf_parameters.append({
            'ParameterKey': key,
            'ParameterValue': value
        })
    
    try:
        if stack_exists:
            # Обновляем существующий стек
            logger.info(f"Обновление существующего стека: {stack_name}")
            cf.update_stack(
                StackName=stack_name,
                TemplateBody=open(template_file).read(),
                Parameters=cf_parameters,
                Capabilities=['CAPABILITY_IAM']
            )
            logger.info(f"Запрос на обновление стека отправлен успешно")
        else:
            # Создаем новый стек
            logger.info(f"Создание нового стека: {stack_name}")
            cf.create_stack(
                StackName=stack_name,
                TemplateBody=open(template_file).read(),
                Parameters=cf_parameters,
                Capabilities=['CAPABILITY_IAM']
            )
            logger.info(f"Запрос на создание стека отправлен успешно")
        
        return True
    except ClientError as e:
        if 'No updates are to be performed' in str(e):
            logger.info("Стек не требует обновления, изменений нет")
            return True
        logger.error(f"Ошибка при работе со стеком: {e}")
        return False

def get_stack_outputs(stack_name):
    """Получает выходные данные CloudFormation стека."""
    logger.info(f"Получение информации о стеке: {stack_name}")
    cf = boto3.client('cloudformation')
    try:
        response = cf.describe_stacks(StackName=stack_name)
        outputs = {}
        for output in response['Stacks'][0]['Outputs']:
            outputs[output['OutputKey']] = output['OutputValue']
        return outputs
    except ClientError as e:
        logger.error(f"Ошибка при получении информации о стеке: {e}")
        return None

def main():
    """Основная функция скрипта."""
    parser = argparse.ArgumentParser(description='Упаковка и развертывание административного интерфейса Tarot Bot')
    parser.add_argument('--stage', default='dev', help='Стадия деплоя (dev, test, prod)')
    parser.add_argument('--admin-username', help='Имя пользователя для админки')
    parser.add_argument('--admin-password', help='Пароль для админки')
    parser.add_argument('--package-only', action='store_true', help='Только создать пакет без деплоя')
    parser.add_argument('--output', default='admin_lambda.zip', help='Имя выходного ZIP-файла')
    parser.add_argument('--requirements', default='requirements-admin-lambda.txt', help='Имя файла с зависимостями')
    
    args = parser.parse_args()
    
    # Создаем пакет
    create_package(args.output, args.requirements)
    
    if args.package_only:
        logger.info("Пакет создан. Деплой пропущен из-за флага --package-only")
        return
    
    # Проверяем наличие учетных данных для администратора
    if not args.admin_username or not args.admin_password:
        admin_username = os.environ.get('ADMIN_USERNAME')
        admin_password = os.environ.get('ADMIN_PASSWORD')
        
        if not admin_username or not admin_password:
            logger.error("Укажите учетные данные администратора через аргументы --admin-username и --admin-password или установите переменные окружения ADMIN_USERNAME и ADMIN_PASSWORD")
            sys.exit(1)
        
        args.admin_username = admin_username
        args.admin_password = admin_password
    
    # Получаем параметры из переменных окружения или AWS SSM
    telegram_bot_token = os.environ.get('TELEGRAM_BOT_TOKEN')
    openai_api_key = os.environ.get('OPENAI_API_KEY')
    
    if not telegram_bot_token or not openai_api_key:
        logger.error("Установите переменные окружения TELEGRAM_BOT_TOKEN и OPENAI_API_KEY")
        sys.exit(1)
    
    # Определяем имена ресурсов AWS
    region = boto3.session.Session().region_name
    account_id = boto3.client('sts').get_caller_identity()['Account']
    stack_name = f"tarot-bot-admin-stack-{args.stage}"
    bucket_name = f"tarot-bot-deployment-{account_id}-{region}-{args.stage}"
    s3_key = f"tarot-bot-admin/admin-lambda-{args.stage}.zip"
    function_name = f"tarot-bot-admin-{args.stage}"
    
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
    
    # Создаем или обновляем стек CloudFormation
    parameters = {
        'Stage': args.stage,
        'AdminUsername': args.admin_username,
        'AdminPassword': args.admin_password,
        'TelegramBotToken': telegram_bot_token,
        'OpenAIApiKey': openai_api_key,
        'DeploymentBucket': bucket_name,
        'DeploymentPackage': s3_key
    }
    
    if not create_admin_stack(stack_name, 'admin-cloudformation-template.yaml', parameters):
        logger.error("Не удалось создать/обновить CloudFormation стек")
        sys.exit(1)
    
    logger.info("Процесс создания/обновления стека запущен успешно")
    logger.info("Для мониторинга процесса используйте AWS Console или выполните команду:")
    logger.info(f"aws cloudformation describe-stacks --stack-name {stack_name} --query 'Stacks[0].StackStatus'")
    
    # Получаем и выводим URL-адреса для доступа
    logger.info("Через несколько минут приложение будет доступно по следующим URL:")
    logger.info(f"API Gateway: https://<API-ID>.execute-api.{region}.amazonaws.com/{args.stage}/")
    logger.info("CloudFront: https://<CloudFront-ID>.cloudfront.net/")
    logger.info("")
    logger.info("Точные URL-адреса будут доступны после завершения создания стека.")
    logger.info("Для получения URL выполните:")
    logger.info(f"aws cloudformation describe-stacks --stack-name {stack_name} --query 'Stacks[0].Outputs'")

if __name__ == "__main__":
    main()