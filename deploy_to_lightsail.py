#!/usr/bin/env python3
"""
Скрипт для подготовки и деплоя Telegram-бота на Amazon Lightsail.
Подготавливает архив с кодом и создает скрипты для установки и запуска бота.
"""
import os
import sys
import json
import logging
import subprocess
import zipfile
import argparse
from datetime import datetime
import platform

# Настройка логирования
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

# Имя архива с кодом
ARCHIVE_NAME = "tarot_bot_deployment.zip"
# Имя скрипта для установки
SETUP_SCRIPT_NAME = "setup_lightsail.sh"
# Имя скрипта для запуска бота
START_SCRIPT_NAME = "start_bot_lightsail.sh"
# Имя каталога для временных файлов
TEMP_DIR = "deploy_temp"

# Список файлов и каталогов, которые нужно включить в архив
FILES_TO_INCLUDE = [
    "main.py",
    "bot.py",
    "config.py",
    "dynamo_models.py",
    "dynamo_tarot_data.py",
    "dynamo_bot_texts.py",
    "dynamo_buttons.py",
    "dynamo_handlers.py",
    "complex_reading_handler.py",
    "gpt_handler.py",
    "default_bot_texts.json",
    "templates",
    "static",
    "fastapi_app.py",
    ".env",
    "requirements-lightsail.txt",
]

# Список файлов и каталогов, которые нужно исключить из архива
FILES_TO_EXCLUDE = [
    "__pycache__",
    "*.pyc",
    "*.pyo",
    "*.log",
    "*.lock",
    "*.zip",
    "venv",
    ".git",
    ".idea",
    ".vscode",
    "node_modules",
    "lambda-package*",
    "deploy_temp",
]

def run_command(command, cwd=None, shell=True):
    """
    Выполняет команду и выводит результат.
    
    Args:
        command: Команда для выполнения
        cwd: Рабочая директория
        shell: Использовать оболочку для выполнения команды
        
    Returns:
        int: Код возврата
    """
    logger.info(f"Выполнение команды: {command}")
    process = subprocess.Popen(
        command,
        shell=shell,
        cwd=cwd,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    stdout, stderr = process.communicate()

    if stdout:
        logger.info(f"STDOUT: {stdout}")
    if stderr:
        logger.warning(f"STDERR: {stderr}")

    if process.returncode != 0:
        logger.error(f"Ошибка выполнения команды: {command}")
        logger.error(f"Код ошибки: {process.returncode}")
    
    return process.returncode


def create_setup_script():
    """
    Создает скрипт для установки и настройки бота на Lightsail.
    
    Returns:
        str: Путь к созданному скрипту
    """
    # Создаем временный каталог, если он не существует
    if not os.path.exists(TEMP_DIR):
        os.makedirs(TEMP_DIR)
    
    setup_script_path = os.path.join(TEMP_DIR, SETUP_SCRIPT_NAME)
    
    with open(setup_script_path, "w") as f:
        f.write("""#!/bin/bash
# Скрипт для установки и настройки Telegram-бота на Amazon Lightsail

# Обновление пакетов
sudo apt-get update
sudo apt-get upgrade -y

# Установка необходимых пакетов
sudo apt-get install -y python3 python3-pip python3-venv zip unzip git supervisor nginx

# Создание виртуального окружения
python3 -m venv venv
source venv/bin/activate

# Установка зависимостей
pip install --upgrade pip
pip install -r requirements-lightsail.txt

# Настройка supervisor для автоматического запуска бота
cat > /tmp/tarot_bot.conf << 'EOF'
[program:tarot_bot]
command=/bin/bash /home/ubuntu/start_bot_lightsail.sh
directory=/home/ubuntu
user=ubuntu
autostart=true
autorestart=true
stderr_logfile=/var/log/tarot_bot.err.log
stdout_logfile=/var/log/tarot_bot.out.log
environment=PATH="/home/ubuntu/venv/bin:%(ENV_PATH)s"
EOF

sudo cp /tmp/tarot_bot.conf /etc/supervisor/conf.d/tarot_bot.conf
sudo supervisorctl reread
sudo supervisorctl update

# Настройка Nginx для административного интерфейса
cat > /tmp/tarot_bot_admin.conf << 'EOF'
server {
    listen 80;
    server_name _;
    location / {
        proxy_pass http://127.0.0.1:5000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
EOF

sudo cp /tmp/tarot_bot_admin.conf /etc/nginx/sites-available/tarot_bot_admin
sudo ln -sf /etc/nginx/sites-available/tarot_bot_admin /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl restart nginx

echo "Установка и настройка бота завершена"
""")
    
    # Делаем скрипт исполняемым
    os.chmod(setup_script_path, 0o755)
    
    return setup_script_path


def create_start_script():
    """
    Создает скрипт для запуска бота на Lightsail.
    
    Returns:
        str: Путь к созданному скрипту
    """
    # Создаем временный каталог, если он не существует
    if not os.path.exists(TEMP_DIR):
        os.makedirs(TEMP_DIR)
    
    start_script_path = os.path.join(TEMP_DIR, START_SCRIPT_NAME)
    
    with open(start_script_path, "w") as f:
        f.write("""#!/bin/bash
# Скрипт для запуска Telegram-бота на Amazon Lightsail

# Активация виртуального окружения
source /home/ubuntu/venv/bin/activate

# Запуск бота с административным интерфейсом
cd /home/ubuntu
python main.py
""")
    
    # Делаем скрипт исполняемым
    os.chmod(start_script_path, 0o755)
    
    return start_script_path


def create_requirements_file():
    """
    Создает файл с зависимостями для Lightsail.
    
    Returns:
        str: Путь к созданному файлу
    """
    requirements_path = "requirements-lightsail.txt"
    
    with open(requirements_path, "w") as f:
        f.write("""python-telegram-bot>=20.0,<21.0
pynamodb>=6.0.0,<7.0.0
boto3>=1.28.0,<2.0.0
openai>=1.0.0,<2.0.0
requests>=2.31.0,<3.0.0
python-dotenv>=1.0.0,<2.0.0
fastapi>=0.109.2
pydantic>=2.6.1
uvicorn>=0.27.1
jinja2>=3.1.3
python-multipart>=0.0.7
gunicorn>=21.2.0
""")
    
    return requirements_path


def create_deployment_archive():
    """
    Создает ZIP-архив с кодом и скриптами для деплоя.
    
    Returns:
        str: Путь к созданному архиву
    """
    # Создаем скрипты для установки и запуска
    setup_script_path = create_setup_script()
    start_script_path = create_start_script()
    requirements_path = create_requirements_file()
    
    # Добавляем созданные файлы в список файлов для включения в архив
    files_to_include = FILES_TO_INCLUDE + [
        setup_script_path,
        start_script_path,
        requirements_path,
    ]
    
    # Создаем архив
    archive_path = os.path.join(TEMP_DIR, ARCHIVE_NAME)
    
    logger.info(f"Создание архива: {archive_path}")
    with zipfile.ZipFile(archive_path, "w", zipfile.ZIP_DEFLATED) as zipf:
        # Добавляем файлы в корень архива
        for file_or_dir in files_to_include:
            if os.path.isfile(file_or_dir):
                # Если это файл из временного каталога, изменяем путь
                if file_or_dir.startswith(TEMP_DIR):
                    arcname = os.path.basename(file_or_dir)
                else:
                    arcname = file_or_dir
                
                zipf.write(file_or_dir, arcname)
                logger.info(f"Добавлен файл: {file_or_dir} -> {arcname}")
            elif os.path.isdir(file_or_dir):
                # Если это директория, добавляем все файлы внутри нее
                for dirpath, dirnames, filenames in os.walk(file_or_dir):
                    # Пропускаем исключенные каталоги
                    for excluded_pattern in FILES_TO_EXCLUDE:
                        dirnames[:] = [d for d in dirnames if not (
                            d == excluded_pattern
                            or (
                                "*" in excluded_pattern
                                and d.endswith(excluded_pattern.replace("*", ""))
                            )
                        )]
                    
                    # Пропускаем исключенные файлы
                    for f in filenames:
                        skip = False
                        for excluded_pattern in FILES_TO_EXCLUDE:
                            if (
                                f == excluded_pattern
                                or (
                                    "*" in excluded_pattern
                                    and f.endswith(excluded_pattern.replace("*", ""))
                                )
                            ):
                                skip = True
                                break
                        
                        if skip:
                            continue
                        
                        file_path = os.path.join(dirpath, f)
                        arcname = os.path.join(os.path.relpath(dirpath, os.getcwd()), f)
                        zipf.write(file_path, arcname)
                        logger.info(f"Добавлен файл: {file_path} -> {arcname}")
    
    logger.info(f"Архив создан: {archive_path}")
    
    return archive_path


def create_lightsail_instance(instance_name, key_pair_name, blueprint_id, bundle_id, region):
    """
    Создает инстанс Amazon Lightsail.
    
    Args:
        instance_name: Имя инстанса
        key_pair_name: Имя ключевой пары
        blueprint_id: ID образа (blueprint)
        bundle_id: ID типа инстанса (bundle)
        region: Регион AWS
        
    Returns:
        bool: True, если инстанс создан успешно, иначе False
    """
    logger.info(f"Создание инстанса Lightsail: {instance_name}")
    
    # Формируем команду для создания инстанса
    command = (
        f"aws lightsail create-instances "
        f"--instance-names {instance_name} "
        f"--availability-zone {region}a "
        f"--blueprint-id {blueprint_id} "
        f"--bundle-id {bundle_id} "
    )
    
    if key_pair_name:
        command += f"--key-pair-name {key_pair_name} "
    
    # Выполняем команду
    if run_command(command) == 0:
        logger.info(f"Инстанс {instance_name} создан успешно")
        return True
    else:
        logger.error(f"Ошибка создания инстанса {instance_name}")
        return False


def wait_for_instance(instance_name, region):
    """
    Ожидает, пока инстанс Lightsail будет готов.
    
    Args:
        instance_name: Имя инстанса
        region: Регион AWS
        
    Returns:
        bool: True, если инстанс готов, иначе False
    """
    logger.info(f"Ожидание готовности инстанса: {instance_name}")
    
    # Формируем команду для проверки статуса инстанса
    command = (
        f"aws lightsail get-instance --instance-name {instance_name} "
        f"--region {region} --query 'instance.state.name' --output text"
    )
    
    # Ожидаем, пока инстанс будет в состоянии 'running'
    max_attempts = 30
    for attempt in range(max_attempts):
        process = subprocess.Popen(
            command,
            shell=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        stdout, stderr = process.communicate()
        
        if process.returncode == 0 and stdout.strip() == 'running':
            logger.info(f"Инстанс {instance_name} готов")
            return True
        
        logger.info(f"Инстанс {instance_name} в состоянии: {stdout.strip()}")
        logger.info(f"Ожидание... (попытка {attempt + 1}/{max_attempts})")
        
        # Ждем 10 секунд перед следующей проверкой
        import time
        time.sleep(10)
    
    logger.error(f"Инстанс {instance_name} не готов после {max_attempts} попыток")
    return False


def upload_deployment_archive(instance_name, archive_path, region):
    """
    Загружает архив с кодом на инстанс Lightsail.
    
    Args:
        instance_name: Имя инстанса
        archive_path: Путь к архиву
        region: Регион AWS
        
    Returns:
        bool: True, если архив загружен успешно, иначе False
    """
    logger.info(f"Загрузка архива на инстанс: {instance_name}")
    
    # Получаем IP-адрес инстанса
    command = (
        f"aws lightsail get-instance --instance-name {instance_name} "
        f"--region {region} --query 'instance.publicIpAddress' --output text"
    )
    
    process = subprocess.Popen(
        command,
        shell=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    stdout, stderr = process.communicate()
    
    if process.returncode != 0:
        logger.error(f"Ошибка получения IP-адреса инстанса: {stderr}")
        return False
    
    ip_address = stdout.strip()
    logger.info(f"IP-адрес инстанса: {ip_address}")
    
    # Формируем команду для загрузки архива на инстанс
    # В зависимости от платформы используем scp или pscp (если Windows)
    scp_command = "scp"
    if platform.system() == "Windows":
        scp_command = "pscp"
    
    command = (
        f"{scp_command} -i {instance_name}.pem -o StrictHostKeyChecking=no "
        f"{archive_path} ubuntu@{ip_address}:/home/ubuntu/{ARCHIVE_NAME}"
    )
    
    # Выполняем команду
    if run_command(command) == 0:
        logger.info(f"Архив загружен на инстанс {instance_name}")
        return True
    else:
        logger.error(f"Ошибка загрузки архива на инстанс {instance_name}")
        return False


def setup_instance(instance_name, region):
    """
    Настраивает инстанс Lightsail для запуска бота.
    
    Args:
        instance_name: Имя инстанса
        region: Регион AWS
        
    Returns:
        bool: True, если настройка выполнена успешно, иначе False
    """
    logger.info(f"Настройка инстанса: {instance_name}")
    
    # Получаем IP-адрес инстанса
    command = (
        f"aws lightsail get-instance --instance-name {instance_name} "
        f"--region {region} --query 'instance.publicIpAddress' --output text"
    )
    
    process = subprocess.Popen(
        command,
        shell=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    stdout, stderr = process.communicate()
    
    if process.returncode != 0:
        logger.error(f"Ошибка получения IP-адреса инстанса: {stderr}")
        return False
    
    ip_address = stdout.strip()
    logger.info(f"IP-адрес инстанса: {ip_address}")
    
    # Формируем команду для выполнения настройки на инстансе
    # Сначала распаковываем архив, затем запускаем скрипт установки
    ssh_command = (
        f"ssh -i {instance_name}.pem -o StrictHostKeyChecking=no "
        f"ubuntu@{ip_address} 'unzip -o {ARCHIVE_NAME} && chmod +x {SETUP_SCRIPT_NAME} && ./{SETUP_SCRIPT_NAME}'"
    )
    
    # Выполняем команду
    if run_command(ssh_command) == 0:
        logger.info(f"Инстанс {instance_name} настроен успешно")
        return True
    else:
        logger.error(f"Ошибка настройки инстанса {instance_name}")
        return False


def open_instance_ports(instance_name, region):
    """
    Открывает порты на инстансе Lightsail для доступа к административному интерфейсу.
    
    Args:
        instance_name: Имя инстанса
        region: Регион AWS
        
    Returns:
        bool: True, если порты открыты успешно, иначе False
    """
    logger.info(f"Открытие портов на инстансе: {instance_name}")
    
    # Формируем команду для открытия порта 80 (HTTP)
    command = (
        f"aws lightsail open-instance-public-ports "
        f"--instance-name {instance_name} "
        f"--region {region} "
        f"--port-info fromPort=80,toPort=80,protocol=TCP"
    )
    
    # Выполняем команду
    if run_command(command) == 0:
        logger.info(f"Порт 80 открыт на инстансе {instance_name}")
        return True
    else:
        logger.error(f"Ошибка открытия порта 80 на инстансе {instance_name}")
        return False


def create_key_pair(key_pair_name, region):
    """
    Создает ключевую пару для доступа к инстансу Lightsail.
    
    Args:
        key_pair_name: Имя ключевой пары
        region: Регион AWS
        
    Returns:
        bool: True, если ключевая пара создана успешно, иначе False
    """
    logger.info(f"Создание ключевой пары: {key_pair_name}")
    
    # Формируем команду для создания ключевой пары
    command = (
        f"aws lightsail create-key-pair "
        f"--key-pair-name {key_pair_name} "
        f"--region {region} "
        f"--query 'privateKeyBase64' --output text"
    )
    
    # Выполняем команду
    process = subprocess.Popen(
        command,
        shell=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    stdout, stderr = process.communicate()
    
    if process.returncode != 0:
        logger.error(f"Ошибка создания ключевой пары: {stderr}")
        return False
    
    # Сохраняем приватный ключ в файл
    with open(f"{key_pair_name}.pem", "w") as f:
        f.write(stdout)
    
    # Устанавливаем правильные права доступа к файлу
    if platform.system() != "Windows":
        os.chmod(f"{key_pair_name}.pem", 0o600)
    
    logger.info(f"Ключевая пара {key_pair_name} создана и сохранена в {key_pair_name}.pem")
    return True


def deploy_to_lightsail(args):
    """
    Основная функция для развертывания бота на Amazon Lightsail.
    
    Args:
        args: Аргументы командной строки
        
    Returns:
        int: Код возврата (0 - успех, 1 - ошибка)
    """
    try:
        # Создаем архив с кодом и скриптами
        archive_path = create_deployment_archive()
        
        # Создаем ключевую пару для доступа к инстансу
        if not create_key_pair(args.instance_name, args.region):
            return 1
        
        # Создаем инстанс Lightsail
        if not create_lightsail_instance(
            args.instance_name,
            args.instance_name,
            args.blueprint_id,
            args.bundle_id,
            args.region,
        ):
            return 1
        
        # Ожидаем, пока инстанс будет готов
        if not wait_for_instance(args.instance_name, args.region):
            return 1
        
        # Загружаем архив на инстанс
        if not upload_deployment_archive(args.instance_name, archive_path, args.region):
            return 1
        
        # Настраиваем инстанс
        if not setup_instance(args.instance_name, args.region):
            return 1
        
        # Открываем порты на инстансе
        if not open_instance_ports(args.instance_name, args.region):
            return 1
        
        # Получаем IP-адрес инстанса
        command = (
            f"aws lightsail get-instance --instance-name {args.instance_name} "
            f"--region {args.region} --query 'instance.publicIpAddress' --output text"
        )
        
        process = subprocess.Popen(
            command,
            shell=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        stdout, stderr = process.communicate()
        
        if process.returncode != 0:
            logger.error(f"Ошибка получения IP-адреса инстанса: {stderr}")
            return 1
        
        ip_address = stdout.strip()
        
        # Выводим информацию об успешном деплое
        logger.info("=" * 50)
        logger.info("Деплой успешно завершен!")
        logger.info("=" * 50)
        logger.info(f"Инстанс: {args.instance_name}")
        logger.info(f"IP-адрес: {ip_address}")
        logger.info(f"Административный интерфейс: http://{ip_address}/")
        logger.info("")
        logger.info("Для подключения к инстансу используйте команду:")
        logger.info(f"ssh -i {args.instance_name}.pem ubuntu@{ip_address}")
        logger.info("=" * 50)
        
        return 0
    except Exception as e:
        logger.error(f"Ошибка во время деплоя: {e}")
        return 1


def parse_arguments():
    """
    Парсит аргументы командной строки.
    
    Returns:
        argparse.Namespace: Аргументы командной строки
    """
    parser = argparse.ArgumentParser(description="Деплой Telegram-бота на Amazon Lightsail")
    
    parser.add_argument(
        "--instance-name",
        default="tarot-bot",
        help="Имя инстанса Lightsail (по умолчанию: tarot-bot)",
    )
    parser.add_argument(
        "--blueprint-id",
        default="ubuntu_20_04",
        help="ID образа (blueprint) (по умолчанию: ubuntu_20_04)",
    )
    parser.add_argument(
        "--bundle-id",
        default="nano_2_0",
        help="ID типа инстанса (bundle) (по умолчанию: nano_2_0)",
    )
    parser.add_argument(
        "--region",
        default="eu-north-1",
        help="Регион AWS (по умолчанию: eu-north-1)",
    )
    
    return parser.parse_args()


if __name__ == "__main__":
    # Парсим аргументы командной строки
    args = parse_arguments()
    
    # Запускаем деплой
    sys.exit(deploy_to_lightsail(args))