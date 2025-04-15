# Руководство по деплою Tarot Bot на Amazon Lightsail

Это руководство описывает процесс развертывания Telegram-бота для Таро на Amazon Lightsail с использованием Docker и Docker Compose.

## Предварительные требования

Для успешного деплоя вам понадобится:

1. **AWS аккаунт**
2. **AWS CLI**, установленный и настроенный на вашем компьютере:
   ```bash
   pip install awscli
   aws configure
   ```
3. **Токен Telegram бота**, полученный от @BotFather
4. **API-ключ OpenAI** для генерации интерпретаций Таро
5. **AWS ключи доступа** для работы с DynamoDB

## Структура проекта для деплоя

Основные файлы, необходимые для деплоя:

- `compose.yaml` - конфигурация Docker Compose
- `Dockerfile.bot` - Dockerfile для Telegram-бота
- `Dockerfile.admin` - Dockerfile для административного интерфейса
- `nginx/conf.d/default.conf` - конфигурация Nginx
- `requirements-lightsail.txt` - зависимости Python
- `.env.example` - пример файла с переменными окружения
- `deploy_to_lightsail.sh` - скрипт для автоматического деплоя
- `lightsail-user-data.sh` - скрипт инициализации Lightsail инстанса

## Способы деплоя

### Способ 1: Автоматический деплой с использованием скрипта

1. Настройте файл `.env` на основе `.env.example`:

   ```bash
   cp .env.example .env
   nano .env  # Отредактируйте значения переменных
   ```

2. Запустите скрипт деплоя:

   ```bash
   ./deploy_to_lightsail.sh
   ```

   Скрипт выполнит следующие действия:
   - Создаст ключевую пару для SSH-подключения
   - Создаст инстанс Lightsail
   - Настроит порты и правила безопасности
   - Скопирует файлы проекта на инстанс
   - Запустит приложение с использованием Docker Compose

3. После успешного деплоя вы получите:
   - IP-адрес инстанса
   - Ссылку на административный интерфейс
   - Инструкции по подключению к инстансу через SSH

### Способ 2: Ручной деплой на существующий сервер

1. На сервере установите Docker и Docker Compose:

   ```bash
   # Установка Docker
   curl -fsSL https://get.docker.com -o get-docker.sh
   sudo sh get-docker.sh
   
   # Установка Docker Compose
   sudo curl -L "https://github.com/docker/compose/releases/download/v2.22.0/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
   sudo chmod +x /usr/local/bin/docker-compose
   ```

2. Скопируйте файлы проекта на сервер:

   ```bash
   # Создаем архив с файлами проекта
   zip -r tarot-bot.zip compose.yaml Dockerfile.bot Dockerfile.admin nginx requirements-lightsail.txt .env.example main.py bot.py config.py ...
   
   # Копируем архив на сервер
   scp tarot-bot.zip user@your_server:/path/to/destination/
   
   # Распаковываем архив на сервере
   ssh user@your_server "cd /path/to/destination && unzip tarot-bot.zip"
   ```

3. Создайте и настройте файл `.env` на сервере:

   ```bash
   ssh user@your_server "cd /path/to/destination && cp .env.example .env && nano .env"
   ```

4. Запустите приложение с использованием Docker Compose:

   ```bash
   ssh user@your_server "cd /path/to/destination && docker-compose up -d"
   ```

## Настройка Webhook для Telegram бота

После успешного деплоя необходимо настроить Webhook для Telegram бота:

```bash
curl -X POST "https://api.telegram.org/bot<YOUR_BOT_TOKEN>/setWebhook?url=<YOUR_SERVER_IP>/api/webhook"
```

Замените `<YOUR_BOT_TOKEN>` на ваш токен Telegram бота, а `<YOUR_SERVER_IP>` на IP-адрес или домен вашего сервера.

## Мониторинг и обслуживание

### Просмотр логов

```bash
# Логи Telegram бота
docker-compose logs -f tarot-bot

# Логи административного интерфейса
docker-compose logs -f admin-interface

# Логи Nginx
docker-compose logs -f nginx
```

### Перезапуск сервисов

```bash
# Перезапуск всех сервисов
docker-compose restart

# Перезапуск конкретного сервиса
docker-compose restart tarot-bot
```

### Обновление приложения

1. Внесите изменения в код
2. Пересоберите и перезапустите контейнеры:

   ```bash
   docker-compose up -d --build
   ```

## Настройка домена и HTTPS (опционально)

Для настройки домена и HTTPS вам потребуется:

1. Зарегистрировать домен и настроить DNS для указания на IP-адрес вашего сервера
2. Установить и настроить Certbot для получения SSL-сертификата:

   ```bash
   # Установка Certbot
   sudo apt-get update
   sudo apt-get install certbot python3-certbot-nginx
   
   # Получение сертификата
   sudo certbot --nginx -d yourdomain.com
   ```

3. Обновить конфигурацию Nginx для использования SSL-сертификата

## Решение проблем

### Проблема: Бот не отвечает на сообщения

Проверьте:
- Статус сервисов: `docker-compose ps`
- Логи бота: `docker-compose logs tarot-bot`
- Настройку Webhook: `curl -X POST "https://api.telegram.org/bot<YOUR_BOT_TOKEN>/getWebhookInfo"`

### Проблема: Административный интерфейс недоступен

Проверьте:
- Статус сервисов: `docker-compose ps`
- Логи административного интерфейса: `docker-compose logs admin-interface`
- Конфигурацию Nginx: `docker-compose logs nginx`

## Дополнительная информация

- [Документация Amazon Lightsail](https://aws.amazon.com/lightsail/documentation/)
- [Документация Docker Compose](https://docs.docker.com/compose/)
- [Документация Telegram Bot API](https://core.telegram.org/bots/api)