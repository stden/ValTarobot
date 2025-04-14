# Настройка CI/CD для Tarot Bot

## Обзор выполненных работ

1. **Обновлена конфигурация CI/CD GitHub Actions:**
   - Обновлен файл `ci.yml` для работы с DynamoDB Local вместо PostgreSQL
   - Обновлен файл `deploy.yml` для автоматического деплоя в AWS Lambda
   - Создан файл `deploy-lightsail.yml` для деплоя на AWS Lightsail
   - Создан скрипт `setup_webhook.py` для настройки вебхуков Telegram

2. **Добавлена документация:**
   - Создан файл `README_CICD.md` с подробными инструкциями по CI/CD
   - Описаны все необходимые секреты для GitHub Actions
   - Документировано использование разных веток для разных окружений
   - Добавлены инструкции по мониторингу и отладке

3. **Настроена автоматизация деплоя:**
   - Настроен автоматический запуск тестов перед деплоем
   - Добавлена автоматическая настройка webhook для Telegram
   - Реализована поддержка окружений staging и production
   - Добавлена проверка статуса деплоя после завершения

4. **Добавлен недостающий текст openaidailyenhanced:**
   - Создан скрипт `add_openai_daily_enhanced_text.py` для добавления текста
   - Проверено наличие текста в базе данных

## Примеры использования

### Запуск тестов локально:
```bash
python run_tests.py
```

### Добавление текста в базу данных:
```bash
python add_openai_daily_enhanced_text.py
```

### Ручной запуск деплоя через GitHub UI:
1. Перейдите на вкладку Actions в GitHub
2. Выберите нужный workflow (например, "Deploy to AWS Lambda")
3. Нажмите "Run workflow"
4. Выберите ветку и окружение (staging или production)
5. Нажмите "Run workflow"

## Стратегия ветвления

- `main`/`master` - деплой в AWS Lambda
- `main-eb`/`master-eb` - деплой в AWS Elastic Beanstalk
- `main-lightsail`/`master-lightsail` - деплой в AWS Lightsail
- `development` - разработка новых функций

## Требуемые секреты

### Обязательные
- `AWS_ACCESS_KEY_ID` - ID ключа доступа AWS
- `AWS_SECRET_ACCESS_KEY` - Секретный ключ доступа AWS
- `AWS_REGION` - Регион AWS (по умолчанию: eu-north-1)
- `TELEGRAM_TOKEN` - Токен бота Telegram

### Опциональные
- `AWS_ACCOUNT_ID` - ID аккаунта AWS
- `LAMBDA_FUNCTION_NAME` - Имя Lambda функции
- `S3_BUCKET_NAME` - Имя бакета S3
- `OPENAI_API_KEY` - Ключ API OpenAI
- `STRIPE_SECRET_KEY` - Секретный ключ Stripe