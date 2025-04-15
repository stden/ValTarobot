# Tarot Bot

Telegram-бот для гадания на картах Таро с использованием искусственного интеллекта для интерпретации раскладов.

## Обзор

Tarot Bot - это бот для Telegram, который предоставляет пользователям возможность получать различные расклады Таро:
- Ежедневная карта
- Простой расклад на вопрос
- Комплексный расклад с аналитическими вопросами
- Кельтский крест

Бот использует OpenAI API для генерации интерпретаций карт и ответов на вопросы пользователей.

## Технический стек

- Python 3.9+
- python-telegram-bot 20.0
- AWS DynamoDB для хранения данных
- AWS Lambda для хостинга бота
- FastAPI для административного веб-интерфейса
- GitHub Actions для CI/CD

## Установка и запуск

### Предварительные требования

1. Python 3.9+
2. AWS аккаунт с настроенным DynamoDB
3. Токен Telegram бота (получить у @BotFather)
4. API ключ OpenAI

### Локальная разработка

1. Клонировать репозиторий:
   ```
   git clone https://github.com/username/tarot-bot.git
   cd tarot-bot
   ```

2. Установить зависимости:
   ```
   pip install -r requirements.txt
   ```

3. Создать файл `.env` и добавить переменные окружения:
   ```
   TELEGRAM_BOT_TOKEN=ваш_токен_бота
   OPENAI_API_KEY=ваш_ключ_openai
   AWS_ACCESS_KEY_ID=ваш_aws_ключ
   AWS_SECRET_ACCESS_KEY=ваш_aws_секрет
   AWS_REGION=us-east-1
   ```

4. Запустить бота:
   ```
   python main.py
   ```

### Запуск с использованием Docker

1. Собрать Docker-образ:
   ```
   docker build -t tarot-bot .
   ```

2. Запустить контейнер:
   ```
   docker run -d --env-file .env --name tarot-bot tarot-bot
   ```

## Деплой

### Деплой на AWS Lambda

1. Установить зависимости для деплоя:
   ```
   pip install boto3 requests
   ```

2. Запустить скрипт деплоя:
   ```
   bash deploy_lambda_optimized.sh
   ```

### Деплой на AWS Elastic Beanstalk

1. Установить AWS EB CLI:
   ```
   pip install awsebcli
   ```

2. Запустить скрипт деплоя:
   ```
   bash deploy_to_eb.sh
   ```

## CI/CD с GitHub Actions

Проект настроен для автоматического тестирования и деплоя с использованием GitHub Actions. Подробная информация о настройке CI/CD приведена в файле [README_CICD.md](README_CICD.md).

### Основные workflow:

1. **Test** - запускает тесты и линтинг при push в ветки main, master, development
2. **Deploy to AWS Lambda** - деплоит бота в AWS Lambda при push в ветки main, master
3. **Deploy to Elastic Beanstalk** - деплоит бота в AWS Elastic Beanstalk при push в ветки main-eb, master-eb

## Структура проекта

- `bot.py` - основной файл бота, содержит инициализацию и запуск
- `dynamo_handlers.py` - обработчики команд Telegram с использованием DynamoDB
- `dynamo_tarot_data.py` - функции для работы с данными карт Таро
- `dynamo_bot_texts.py` - функции для работы с текстами бота
- `complex_reading_handler.py` - обработчик для комплексных раскладов
- `gpt_handler.py` - интеграция с OpenAI для генерации ответов
- `tarot_cards.json` - данные карт Таро
- `main_web.py` - FastAPI приложение для административного интерфейса
- `lambda_function.py` - точка входа для AWS Lambda
- `application.py` - точка входа для AWS Elastic Beanstalk

## Лицензия

MIT

## Контакты

Для вопросов и предложений свяжитесь с нами по email: example@example.com