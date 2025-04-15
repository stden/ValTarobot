#!/bin/bash
# Скрипт для деплоя Tarot Bot на сервер EC2

# Проверяем, существует ли файл с IP-адресом
if [ ! -f "instance_ip.txt" ]; then
    echo "Error: instance_ip.txt not found. Run create_ec2_instance.sh first."
    exit 1
fi

SERVER_IP=$(cat instance_ip.txt)
KEY_NAME="tarot-bot-key"

# Проверяем, существует ли файл с ключом
if [ ! -f "${KEY_NAME}.pem" ]; then
    echo "Error: ${KEY_NAME}.pem not found."
    exit 1
fi

echo "Deploying Tarot Bot to server at $SERVER_IP..."

# Создаем zip-архив с кодом проекта
echo "Creating project archive..."
git archive --format=zip HEAD -o tarot-bot.zip || { echo "Failed to create archive"; exit 1; }

# Отправляем архив на сервер
echo "Uploading project archive to server..."
scp -i "${KEY_NAME}.pem" tarot-bot.zip ec2-user@$SERVER_IP:~/tarot-bot/ || { echo "Failed to upload archive"; exit 1; }

# Создаем файл с переменными окружения
echo "Creating environment file..."
cat > .env.production << EOF
TELEGRAM_BOT_TOKEN=$TELEGRAM_BOT_TOKEN
AWS_ACCESS_KEY_ID=$AWS_ACCESS_KEY_ID
AWS_SECRET_ACCESS_KEY=$AWS_SECRET_ACCESS_KEY
AWS_DEFAULT_REGION=us-east-1
OPENAI_API_KEY=$OPENAI_API_KEY
EOF

# Отправляем файл с переменными окружения
echo "Uploading environment file..."
scp -i "${KEY_NAME}.pem" .env.production ec2-user@$SERVER_IP:~/tarot-bot/.env || { echo "Failed to upload env file"; exit 1; }

# Настраиваем проект на сервере
echo "Setting up project on server..."
ssh -i "${KEY_NAME}.pem" ec2-user@$SERVER_IP << EOF
    cd ~/tarot-bot
    
    # Распаковываем архив
    unzip -o tarot-bot.zip
    
    # Создаем виртуальное окружение, если его нет
    if [ ! -d "venv" ]; then
        echo "Creating virtual environment..."
        python3 -m venv venv
    fi
    
    # Активируем виртуальное окружение и устанавливаем зависимости
    source venv/bin/activate
    pip install --upgrade pip
    pip install -r requirements.txt
    pip install gunicorn uvicorn
    
    # Инициализируем базу данных и загружаем карты Таро
    python initialize_tarot_cards_batch.py
    
    # Мигрируем OpenAI промпты в DynamoDB
    python migrate_openai_prompts.py
    
    # Загружаем тексты бота и создаем недостающие таблицы
    python create_missing_tables.py
    
    # Добавляем новые тексты для комплексного расклада
    python update_command_descriptions.py
    
    # Добавляем эмоциональный контент в тексты бота
    python update_bot_texts_with_humor.py
    
    # Останавливаем ранее запущенные процессы
    pkill -f "python main.py" || true
    pkill -f "gunicorn" || true
    pkill -f "uvicorn" || true
    
    # Запускаем приложение
    ./start_bot.sh
    
    echo "Deployment complete!"
EOF

# Очищаем временные файлы
echo "Cleaning up..."
rm -f tarot-bot.zip .env.production

echo "Deployment completed successfully!"
echo "Tarot Bot is now running at $SERVER_IP"
echo "Web interface available at: http://$SERVER_IP:5000"