#!/bin/bash

# Скрипт инициализации для Amazon Lightsail
# Автоматически запускается при создании инстанса

# Обновляем систему
apt-get update && apt-get upgrade -y

# Устанавливаем необходимые пакеты
apt-get install -y \
  apt-transport-https \
  ca-certificates \
  curl \
  gnupg \
  lsb-release \
  unzip \
  git

# Устанавливаем Docker
curl -fsSL https://download.docker.com/linux/ubuntu/gpg | gpg --dearmor -o /usr/share/keyrings/docker-archive-keyring.gpg

echo \
  "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/docker-archive-keyring.gpg] https://download.docker.com/linux/ubuntu \
  $(lsb_release -cs) stable" | tee /etc/apt/sources.list.d/docker.list > /dev/null

apt-get update
apt-get install -y docker-ce docker-ce-cli containerd.io

# Устанавливаем Docker Compose
curl -L "https://github.com/docker/compose/releases/download/v2.22.0/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
chmod +x /usr/local/bin/docker-compose

# Создаем директорию проекта
mkdir -p /home/ubuntu/tarot-bot
cd /home/ubuntu/tarot-bot

# Клонирования репозитория (вы должны указать свой репозиторий здесь)
# git clone https://github.com/your-username/tarot-bot.git .

# Создаем файл .env на основе .env.example
if [ -f .env.example ]; then
  cp .env.example .env
  
  # Здесь вы можете автоматически заполнить переменные окружения
  # из параметров AWS Systems Manager Parameter Store или из других источников
  # Например:
  # TELEGRAM_BOT_TOKEN=$(aws ssm get-parameter --name "/tarot-bot/telegram-token" --with-decryption --query "Parameter.Value" --output text)
  # sed -i "s|TELEGRAM_BOT_TOKEN=.*|TELEGRAM_BOT_TOKEN=$TELEGRAM_BOT_TOKEN|g" .env
  
  echo "Файл .env создан на основе .env.example"
else
  echo "Файл .env.example не найден"
fi

# Запускаем Docker Compose
docker-compose up -d

# Настраиваем автозапуск Docker и Docker Compose при загрузке
systemctl enable docker

# Создаем сервис systemd для автозапуска Docker Compose
cat > /etc/systemd/system/tarot-bot.service << 'EOF'
[Unit]
Description=Tarot Bot Docker Compose
Requires=docker.service
After=docker.service

[Service]
Type=oneshot
RemainAfterExit=yes
WorkingDirectory=/home/ubuntu/tarot-bot
ExecStart=/usr/local/bin/docker-compose up -d
ExecStop=/usr/local/bin/docker-compose down
TimeoutStartSec=0

[Install]
WantedBy=multi-user.target
EOF

# Активируем и запускаем сервис
systemctl enable tarot-bot
systemctl start tarot-bot

# Настройка логирования
mkdir -p /var/log/tarot-bot
touch /var/log/tarot-bot/docker.log

# Настройка ротации логов
cat > /etc/logrotate.d/tarot-bot << EOF
/var/log/tarot-bot/*.log {
    daily
    rotate 7
    compress
    delaycompress
    missingok
    notifempty
    create 640 root root
}
EOF

echo "Настройка Amazon Lightsail завершена"