#!/bin/bash

# Скрипт для настройки и запуска Tarot Bot на AWS EC2
# Выполните его от имени пользователя с sudo-правами

# Обновление системы
apt update && apt upgrade -y

# Установка необходимых пакетов
apt install -y python3 python3-pip python3-venv git nginx certbot python3-certbot-nginx postgresql postgresql-contrib

# Создание пользователя для запуска бота (если не существует)
if ! id -u tarotbot &>/dev/null; then
    useradd -m -s /bin/bash tarotbot
    echo "Пользователь tarotbot создан"
fi

# Создание каталога для приложения
mkdir -p /opt/tarotbot
chown -R tarotbot:tarotbot /opt/tarotbot

# Клонирование репозитория (замените на URL вашего репозитория)
cd /opt/tarotbot
su -c "git clone https://github.com/yourusername/tarotbot.git ." tarotbot

# Создание виртуального окружения
su -c "python3 -m venv venv" tarotbot
su -c "source venv/bin/activate && pip install -r deployment/requirements.txt" tarotbot

# Настройка PostgreSQL
sudo -u postgres psql -c "CREATE USER tarotuser WITH PASSWORD 'your_secure_password';"
sudo -u postgres psql -c "CREATE DATABASE tarotdb OWNER tarotuser;"
sudo -u postgres psql -c "GRANT ALL PRIVILEGES ON DATABASE tarotdb TO tarotuser;"

# Создание файла .env с конфигурацией
cat > /opt/tarotbot/.env << EOF
TELEGRAM_BOT_TOKEN=$TELEGRAM_BOT_TOKEN
OPENAI_API_KEY=$OPENAI_API_KEY
DATABASE_URL=postgresql://tarotuser:your_secure_password@localhost/tarotdb
PORT=8000
FASTAPI_PORT=8000
EOF

chown tarotbot:tarotbot /opt/tarotbot/.env
chmod 600 /opt/tarotbot/.env

# Создание systemd сервиса для бота
cat > /etc/systemd/system/tarotbot.service << EOF
[Unit]
Description=Tarot Bot Telegram Service
After=network.target postgresql.service

[Service]
User=tarotbot
Group=tarotbot
WorkingDirectory=/opt/tarotbot
Environment="PATH=/opt/tarotbot/venv/bin"
EnvironmentFile=/opt/tarotbot/.env
ExecStart=/opt/tarotbot/venv/bin/python main.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
EOF

# Создание systemd сервиса для FastAPI админ-панели
cat > /etc/systemd/system/tarotbot-web.service << EOF
[Unit]
Description=Tarot Bot Web Admin Panel
After=network.target postgresql.service

[Service]
User=tarotbot
Group=tarotbot
WorkingDirectory=/opt/tarotbot
Environment="PATH=/opt/tarotbot/venv/bin"
EnvironmentFile=/opt/tarotbot/.env
ExecStart=/opt/tarotbot/venv/bin/gunicorn --bind 0.0.0.0:5000 --worker-class uvicorn.workers.UvicornWorker main_web:app
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
EOF

# Настройка Nginx
cat > /etc/nginx/sites-available/tarotbot << EOF
server {
    listen 80;
    server_name \$DOMAIN_NAME;

    location / {
        proxy_pass http://localhost:5000;
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
        proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto \$scheme;
    }
}
EOF

ln -sf /etc/nginx/sites-available/tarotbot /etc/nginx/sites-enabled/
nginx -t && systemctl restart nginx

# Включение и запуск сервисов
systemctl daemon-reload
systemctl enable tarotbot tarotbot-web
systemctl start tarotbot tarotbot-web

# Настройка SSL с LetsEncrypt (если указан домен)
if [ ! -z "$DOMAIN_NAME" ]; then
    certbot --nginx -d $DOMAIN_NAME --non-interactive --agree-tos -m $EMAIL
fi

echo "Установка завершена! Бот должен быть запущен и доступен."