#!/bin/bash

# Скрипт для деплоя Tarot Bot на EC2 сервер
# Запускается с локальной машины

# Проверка наличия аргументов
if [ "$#" -lt 2 ]; then
    echo "Использование: $0 <путь_к_ключу_pem> <имя_хоста_или_IP> [каталог_проекта]"
    echo "Пример: $0 ~/tarot-bot-key.pem ubuntu@12.34.56.78 ."
    exit 1
fi

SSH_KEY="$1"
HOST="$2"
PROJECT_DIR="${3:-.}"  # По умолчанию текущий каталог

# Проверка существования ключа
if [ ! -f "$SSH_KEY" ]; then
    echo "Ошибка: Ключ $SSH_KEY не найден"
    exit 1
fi

# Проверка существования каталога проекта
if [ ! -d "$PROJECT_DIR" ]; then
    echo "Ошибка: Каталог проекта $PROJECT_DIR не найден"
    exit 1
fi

echo "Подготовка файлов проекта..."

# Создание архива проекта
TEMP_DIR=$(mktemp -d)
ARCHIVE_NAME="tarotbot_deploy.tar.gz"
ARCHIVE_PATH="$TEMP_DIR/$ARCHIVE_NAME"

tar -czf "$ARCHIVE_PATH" -C "$PROJECT_DIR" . --exclude="venv" --exclude=".git" --exclude="__pycache__" --exclude="*.pyc"

echo "Копирование файлов на сервер..."
scp -i "$SSH_KEY" "$ARCHIVE_PATH" "$HOST:/tmp/"

echo "Установка и настройка на сервере..."
ssh -i "$SSH_KEY" "$HOST" << EOF
    # Проверка наличия sudo
    if ! command -v sudo &> /dev/null; then
        echo "sudo не найден, устанавливаем..."
        apt update && apt install -y sudo
    fi

    # Создание каталога для приложения
    sudo mkdir -p /opt/tarotbot
    sudo chown \$(whoami):\$(whoami) /opt/tarotbot

    # Распаковка архива
    tar -xzf /tmp/$ARCHIVE_NAME -C /opt/tarotbot
    rm /tmp/$ARCHIVE_NAME

    # Проверка наличия setup.sh и его выполнение
    if [ -f "/opt/tarotbot/deployment/setup.sh" ]; then
        echo "Найден скрипт setup.sh, выполняем..."
        cd /opt/tarotbot
        chmod +x deployment/setup.sh
        sudo deployment/setup.sh
    else
        echo "Скрипт setup.sh не найден в архиве"
    fi

    # Перезапуск сервисов если они существуют
    if [ -f "/etc/systemd/system/tarotbot.service" ]; then
        sudo systemctl daemon-reload
        sudo systemctl restart tarotbot
        sudo systemctl restart tarotbot-web
        echo "Сервисы перезапущены"
    fi
EOF

# Удаление временного каталога
rm -rf "$TEMP_DIR"

echo "Деплой завершен!"