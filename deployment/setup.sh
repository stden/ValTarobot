#!/bin/bash
# Скрипт для настройки сервера EC2 для Tarot Bot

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

echo "Setting up server at $SERVER_IP..."

# Ждем, пока SSH будет доступен
echo "Waiting for SSH to become available..."
while ! ssh -i "${KEY_NAME}.pem" -o StrictHostKeyChecking=no -o ConnectTimeout=5 ec2-user@$SERVER_IP echo 'SSH is ready'; do
    echo "Still waiting for SSH..."
    sleep 5
done

# Устанавливаем необходимые пакеты
echo "Installing necessary packages..."
ssh -i "${KEY_NAME}.pem" ec2-user@$SERVER_IP << EOF
    sudo dnf update -y
    sudo dnf install python3 python3-pip git -y
    sudo dnf install amazon-cloudwatch-agent -y
    
    # Создаем директорию для приложения
    mkdir -p ~/tarot-bot
    
    # Создаем директорию для переменных окружения
    mkdir -p ~/.aws
    
    # Настраиваем автозапуск бота после перезагрузки
    echo "@reboot cd ~/tarot-bot && ./start_bot.sh" | crontab -
    
    # Создаем файл запуска
    cat > ~/tarot-bot/start_bot.sh << 'END'
#!/bin/bash
source venv/bin/activate

# Установка региона AWS
export AWS_DEFAULT_REGION=us-east-1

# Создаем лог-директорию
mkdir -p logs

# Запускаем приложение
python main.py >> logs/bot.log 2>&1 &
echo $! > bot.pid

# Запускаем веб-интерфейс
gunicorn --bind 0.0.0.0:5000 --workers 2 main:app >> logs/web.log 2>&1 &
echo $! > web.pid

echo "Tarot Bot and Web Interface started successfully"
echo "Bot PID: $(cat bot.pid)"
echo "Web PID: $(cat web.pid)"
END
    
    chmod +x ~/tarot-bot/start_bot.sh
    
    echo "Server setup complete!"
EOF

echo "Basic server setup complete!"