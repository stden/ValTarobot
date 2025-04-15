# Деплой Telegram бота на AWS EC2

Это руководство по развертыванию Tarot Bot на сервере Amazon EC2.

## Предварительные требования

1. Аккаунт AWS
2. Установленный и настроенный AWS CLI
3. Установленные Git и SSH

## 1. Создание EC2 инстанса

### Автоматический способ

1. Сделайте скрипт исполняемым:
   ```bash
   chmod +x deployment/create_ec2_instance.sh
   ```

2. Запустите скрипт:
   ```bash
   ./deployment/create_ec2_instance.sh
   ```

3. Запишите полученный IP-адрес и путь к ключу для SSH.

### Ручной способ через AWS Console

1. Войдите в [AWS Management Console](https://console.aws.amazon.com/)
2. Перейдите в сервис EC2
3. Нажмите "Launch instance"
4. Выберите Amazon Linux 2 или Ubuntu Server
5. Выберите тип инстанса (t2.micro подходит для начала и входит в бесплатный уровень)
6. Настройте группу безопасности, разрешив входящий трафик на портах:
   - 22 (SSH)
   - 80 (HTTP)
   - 443 (HTTPS)
7. Создайте или выберите существующую ключевую пару для SSH
8. Запустите инстанс и дождитесь его запуска

## 2. Настройка DNS (опционально)

Если у вас есть доменное имя и вы хотите использовать его для веб-интерфейса:

1. В настройках DNS вашего домена добавьте A-запись, указывающую на IP-адрес вашего EC2 инстанса
2. Подождите некоторое время, пока изменения DNS распространятся (может занять до 24 часов)

## 3. Деплой бота

### Автоматический деплой

1. Сделайте скрипт деплоя исполняемым:
   ```bash
   chmod +x deployment/deploy.sh
   ```

2. Запустите скрипт, указав путь к ключу SSH и IP-адрес вашего инстанса:
   ```bash
   ./deployment/deploy.sh /path/to/your-key.pem ubuntu@your-ec2-ip-address
   ```

### Ручной деплой

1. Подключитесь к вашему EC2 инстансу:
   ```bash
   ssh -i /path/to/your-key.pem ubuntu@your-ec2-ip-address
   ```

2. Склонируйте репозиторий проекта:
   ```bash
   git clone https://github.com/yourusername/tarotbot.git /opt/tarotbot
   ```

3. Запустите скрипт настройки:
   ```bash
   cd /opt/tarotbot
   sudo bash deployment/setup.sh
   ```

## 4. Настройка переменных окружения

После деплоя вам необходимо настроить переменные окружения для работы бота:

1. Подключитесь к вашему серверу через SSH
2. Отредактируйте файл .env:
   ```bash
   sudo nano /opt/tarotbot/.env
   ```

3. Укажите следующие переменные:
   ```
   TELEGRAM_BOT_TOKEN=ваш_токен_бота
   OPENAI_API_KEY=ваш_ключ_api_openai
   DATABASE_URL=postgresql://tarotuser:your_secure_password@localhost/tarotdb
   ```

4. Перезапустите сервисы:
   ```bash
   sudo systemctl restart tarotbot tarotbot-web
   ```

## 5. Настройка SSL (для безопасного HTTPS соединения)

Если вы указали доменное имя:

1. Подключитесь к вашему серверу через SSH
2. Запустите Certbot для получения SSL-сертификата:
   ```bash
   sudo certbot --nginx -d ваш_домен.com
   ```

3. Следуйте инструкциям Certbot

## 6. Проверка работы

1. Бот должен быть доступен в Telegram
2. Веб-интерфейс должен быть доступен по адресу:
   - http://ваш_домен.com (или https:// если настроен SSL)
   - http://ваш_ip_адрес (если нет домена)

## Техническое обслуживание

### Обновление бота

Для обновления кода бота используйте скрипт деплоя:

```bash
./deployment/deploy.sh /path/to/your-key.pem ubuntu@your-ec2-ip-address
```

### Просмотр логов

```bash
# Логи Telegram бота
sudo journalctl -u tarotbot

# Логи веб-интерфейса
sudo journalctl -u tarotbot-web
```

### Перезапуск сервисов

```bash
sudo systemctl restart tarotbot
sudo systemctl restart tarotbot-web
```

## Устранение неполадок

1. Проверьте статус сервисов:
   ```bash
   sudo systemctl status tarotbot
   sudo systemctl status tarotbot-web
   ```

2. Проверьте логи на наличие ошибок:
   ```bash
   sudo journalctl -u tarotbot -n 100
   sudo journalctl -u tarotbot-web -n 100
   ```

3. Проверьте соединение с базой данных:
   ```bash
   sudo -u tarotbot psql -h localhost -U tarotuser -d tarotdb
   ```