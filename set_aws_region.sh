#!/bin/bash
# Скрипт для установки переменной окружения AWS_REGION и перезапуска сервисов

# Устанавливаем регион AWS
export AWS_REGION=eu-north-1
echo "AWS_REGION установлен в: $AWS_REGION"

# Проверяем подключение к DynamoDB
echo "Проверка подключения к DynamoDB..."
python check_aws_connection.py

# Инициализируем базу данных
echo "Инициализация DynamoDB..."
python init_dynamodb_data.py

# Перезапускаем сервисы бота
echo "Перезапуск сервисов..."
pkill -f "python main.py" || echo "Процесс бота не найден"
pkill -f "gunicorn" || echo "Процесс веб-интерфейса не найден"

# Запускаем сервисы снова
echo "Запуск сервисов..."
gunicorn --bind 0.0.0.0:5000 --reuse-port --reload main:app &
python main.py &

echo "Готово! Сервисы перезапущены с использованием региона $AWS_REGION"