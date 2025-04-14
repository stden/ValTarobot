# Руководство по деплою Tarot Bot в AWS

## Содержание
1. [Требования](#требования)
2. [Подготовка окружения](#подготовка-окружения)
3. [Создание пакета Lambda](#создание-пакета-lambda)
4. [Деплой в AWS Lambda](#деплой-в-aws-lambda)
5. [Настройка webhook для Telegram](#настройка-webhook-для-telegram)
6. [Проверка и отладка](#проверка-и-отладка)
7. [Обновление Lambda функции](#обновление-lambda-функции)
8. [Мониторинг и логирование](#мониторинг-и-логирование)

## Требования

* AWS аккаунт с достаточными правами для создания и управления ресурсами:
  * IAM (Identity and Access Management)
  * Lambda
  * API Gateway
  * DynamoDB
* AWS CLI, настроенный с корректными учетными данными
* Python 3.11 или новее
* Токен Telegram бота (`TELEGRAM_TOKEN`)
* Ключ API для OpenAI (`OPENAI_API_KEY`)

## Подготовка окружения

1. Убедитесь, что все необходимые секреты доступны:

```bash
export AWS_ACCESS_KEY_ID="your_aws_access_key"
export AWS_SECRET_ACCESS_KEY="your_aws_secret_key"
export AWS_REGION="eu-north-1"  # ВАЖНО: используйте тот же регион, где будут храниться данные DynamoDB
export AWS_DEFAULT_REGION="eu-north-1"  # ВАЖНО: должен совпадать с AWS_REGION
export TELEGRAM_TOKEN="your_TELEGRAM_TOKEN"
export OPENAI_API_KEY="your_openai_api_key"
```

> **ВАЖНО о регионах AWS**: Обязательно используйте одинаковые значения для `AWS_REGION` и `AWS_DEFAULT_REGION`. База данных DynamoDB, Lambda-функция и другие ресурсы должны находиться в одном и том же регионе. Если вы уже создали таблицы DynamoDB в определенном регионе, используйте этот регион для деплоя Lambda.

2. Установите необходимые зависимости:

```bash
pip install boto3==1.29.0 python-telegram-bot==20.5 pynamodb==5.5.0 openai==0.28.1
```

> **Примечание**: Указание конкретных версий пакетов помогает избежать проблем совместимости.

## Создание пакета Lambda

В проекте предусмотрен скрипт для автоматического создания пакета Lambda:

```bash
python deploy_to_lambda.py --package
```

Это создаст файл `lambda-package.zip`, содержащий все необходимые файлы для Lambda функции.

## Деплой в AWS Lambda

### Автоматический деплой

Для автоматического деплоя используйте скрипт `deploy_to_lambda.py`:

```bash
python deploy_to_lambda.py --package --setup-webhook
```

Этот скрипт выполнит следующие действия:
1. Создаст пакет Lambda
2. Создаст или обновит IAM роль с необходимыми правами
3. Создаст или обновит Lambda функцию
4. Создаст или обновит API Gateway
5. Настроит webhook для Telegram

### Ручной деплой

Если вы предпочитаете выполнить деплой вручную:

1. Создайте IAM роль для Lambda с правами на использование DynamoDB и CloudWatch Logs:
   - AmazonDynamoDBFullAccess
   - AWSLambdaBasicExecutionRole

2. Создайте Lambda функцию:
   - Runtime: Python 3.11
   - Handler: lambda_function.lambda_handler
   - Роль: созданная выше
   - Память: минимум 256 МБ
   - Таймаут: минимум 30 секунд
   - Загрузите ZIP-архив с кодом

3. Добавьте переменные окружения для Lambda:
   - `TELEGRAM_TOKEN`: токен Telegram бота
   - `OPENAI_API_KEY`: ключ API для OpenAI
   - `AWS_LAMBDA_DEPLOYMENT`: "true"
   - `AWS_REGION`: регион AWS
   - `AWS_ACCESS_KEY_ID` и `AWS_SECRET_ACCESS_KEY`: учетные данные AWS

4. Создайте REST API в API Gateway:
   - Создайте ресурс `/webhook`
   - Добавьте метод POST для ресурса
   - Настройте интеграцию с Lambda функцией
   - Разверните API (Deploy)

## Настройка webhook для Telegram

После деплоя вы можете настроить webhook для Telegram бота с помощью скрипта `setup_webhook.py`:

```bash
python setup_webhook.py --url https://your-api-gateway-id.execute-api.region.amazonaws.com/prod/webhook
```

Или проверить текущий статус webhook:

```bash
python setup_webhook.py --info
```

## Проверка и отладка

### Проверка развертывания

1. Отправьте сообщение боту в Telegram
2. Проверьте логи Lambda функции в AWS CloudWatch
3. Проверьте метрики Lambda и API Gateway для мониторинга производительности

### Отладка распространенных проблем

1. **Бот не отвечает на сообщения:**
   - Проверьте, что webhook настроен корректно: `python setup_webhook.py --info`
   - Проверьте логи Lambda в CloudWatch
   - Убедитесь, что все переменные окружения установлены корректно

2. **Ошибки доступа к DynamoDB:**
   - Проверьте, что Lambda роль имеет достаточно прав для доступа к DynamoDB
   - Убедитесь, что таблицы существуют в том же регионе, что и Lambda
   - Проверьте правильность переменных `AWS_REGION` и `AWS_DEFAULT_REGION` (они должны совпадать)
   - При использовании CLI убедитесь, что регион указан явно: `aws dynamodb list-tables --region eu-north-1`

3. **Ошибки с AWS регионами:**
   - Если вы видите ошибки вроде `Could not find the region configuration`, используйте явное указание региона в коде и переменных окружения
   - В файле `config.py` проверьте, что AWS_REGION задан явно, а не только через переменные окружения
   - Для отладки используйте `aws configure get region` чтобы увидеть текущий регион
   - Иногда помогает явное указание региона в вызовах boto3: `boto3.client('dynamodb', region_name='eu-north-1')`

4. **Ошибки таймаута:**
   - Увеличьте таймаут для Lambda функции (по умолчанию 30 секунд)
   - Оптимизируйте код для более быстрого выполнения
   - Рассмотрите возможность увеличения выделенной памяти для Lambda (это также увеличивает вычислительную мощность)

## Обновление Lambda функции

Для обновления Lambda функции после изменений в коде:

```bash
python deploy_to_lambda.py --zip lambda-package.zip
```

## Мониторинг и логирование

### CloudWatch Logs

Все логи Lambda функции автоматически направляются в CloudWatch Logs. Проверяйте их для отладки проблем.

### CloudWatch Metrics

CloudWatch Metrics предоставляет метрики для Lambda и API Gateway, такие как:
- Количество вызовов
- Длительность выполнения
- Ошибки и таймауты
- Использование памяти

### Настройка алармов

Рекомендуется настроить CloudWatch Alarms для отслеживания проблем, например:
- Высокая частота ошибок
- Длительное время выполнения
- Нехватка памяти

## Оптимизация затрат

Для оптимизации затрат на AWS:

1. Настройте подходящий объем памяти для Lambda (баланс между стоимостью и производительностью)
2. Используйте режим Provisioned Concurrency для Lambda, если ожидаете высокую нагрузку
3. Настройте автоматическое масштабирование для DynamoDB
4. Используйте режимы On-Demand для DynamoDB, если нагрузка непредсказуема