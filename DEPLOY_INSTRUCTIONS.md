# Инструкции по деплою Telegram-бота Таро

В этой инструкции описаны два способа деплоя Telegram-бота для карт Таро:
1. Деплой в AWS Lambda через CloudFormation (webhook архитектура)
2. Деплой в AWS Elastic Beanstalk (long polling архитектура)

## Предварительные требования

- Установленный AWS CLI и настроенный доступ к AWS
- Python 3.11 или выше
- Токен Telegram бота (`TELEGRAM_BOT_TOKEN`)
- API ключ OpenAI (`OPENAI_API_KEY`)

## 1. Деплой в AWS Lambda

Lambda-функция используется для обработки webhook-запросов от Telegram API, что обеспечивает более быстрый отклик бота и лучшую масштабируемость.

### Шаги для деплоя в Lambda:

1. Экспортируйте необходимые переменные окружения:
   ```bash
   export TELEGRAM_BOT_TOKEN="ваш_токен_бота"
   export OPENAI_API_KEY="ваш_ключ_openai"
   ```

2. Запустите скрипт деплоя:
   ```bash
   ./deploy_lambda_optimized.sh
   ```

3. Скрипт автоматически выполнит следующие действия:
   - Создаст S3 бакет для хранения кода Lambda
   - Создаст стек CloudFormation с Lambda-функцией и API Gateway
   - Соберет и загрузит пакет кода в S3
   - Обновит код Lambda-функции
   - Настроит webhook для Telegram бота

4. После завершения скрипта вы получите URL, который будет использоваться как webhook для бота.

### Устранение проблем

- Если стек находится в состоянии `ROLLBACK_COMPLETE`, удалите его перед повторным деплоем:
  ```bash
  aws cloudformation delete-stack --stack-name tarot-bot-stack-app-only-prod
  ```

## 2. Деплой в AWS Elastic Beanstalk

Elastic Beanstalk используется для размещения приложения, которое будет опрашивать Telegram API (long polling). Это решение проще в настройке и отладке, но может быть менее эффективным при большом количестве запросов.

### Шаги для деплоя в Elastic Beanstalk:

1. Экспортируйте необходимые переменные окружения:
   ```bash
   export TELEGRAM_BOT_TOKEN="ваш_токен_бота"
   export OPENAI_API_KEY="ваш_ключ_openai"
   ```

2. Установите EB CLI (если еще не установлен):
   ```bash
   pip install awsebcli
   ```

3. Запустите скрипт деплоя:
   ```bash
   ./deploy_to_eb.sh
   ```

4. Скрипт автоматически выполнит следующие действия:
   - Инициализирует Elastic Beanstalk, если это первый запуск
   - Создаст окружение для приложения
   - Настроит переменные окружения
   - Развернет приложение
   - Выведет URL, по которому будет доступен административный интерфейс

### Устранение проблем

- Для просмотра логов:
  ```bash
  eb logs
  ```
- Для подключения к серверу:
  ```bash
  eb ssh
  ```

## 3. Проверка работоспособности

После деплоя:

1. Отправьте сообщение боту в Telegram и убедитесь, что он отвечает
2. Проверьте административный интерфейс:
   - Для Lambda: https://{API_ID}.execute-api.{REGION}.amazonaws.com/{STAGE}/admin
   - Для EB: http://{EB_URL}/admin

## 4. Важные замечания

- **DynamoDB**: Оба варианта деплоя используют AWS DynamoDB для хранения данных.
- **Регион**: По умолчанию используется `eu-north-1` (Стокгольм). Для изменения региона укажите переменную `AWS_REGION`.
- **Масштабирование**: Lambda автоматически масштабируется при увеличении нагрузки, Elastic Beanstalk требует ручной настройки автомасштабирования.

## 5. Удаление ресурсов

### Для Lambda:
```bash
aws cloudformation delete-stack --stack-name tarot-bot-stack-app-only-prod
```

### Для Elastic Beanstalk:
```bash
eb terminate tarot-bot-env
```