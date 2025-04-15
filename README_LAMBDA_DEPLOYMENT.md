# Развертывание Telegram-бота на AWS Lambda

Это руководство описывает, как развернуть Telegram-бота на AWS Lambda с использованием вебхуков вместо длительного опроса.

## Предварительные требования

1. Установленный и настроенный AWS CLI
2. Права доступа к AWS для создания и настройки ресурсов
3. Python 3.9+ установленный локально
4. Токен бота Telegram
5. API-ключ OpenAI

## Процесс развертывания

### 1. Настройка CloudFormation стека

Сначала нужно создать необходимую инфраструктуру в AWS с помощью CloudFormation:

```bash
# Создаем S3-бакет для файлов развертывания
aws s3 mb s3://tarot-bot-deployment-$(aws sts get-caller-identity --query "Account" --output text)-$(aws configure get region)-${STAGE}

# Загружаем пустой zip-архив (временный) для первоначального создания функции
zip -r lambda_package_initial.zip lambda_function.py
aws s3 cp lambda_package_initial.zip s3://tarot-bot-deployment-$(aws sts get-caller-identity --query "Account" --output text)-$(aws configure get region)-${STAGE}/tarot-bot/initial.zip

# Создаем CloudFormation стек
aws cloudformation create-stack \
    --stack-name tarot-bot-stack-${STAGE} \
    --template-body file://cloudformation-template.yaml \
    --capabilities CAPABILITY_IAM \
    --parameters \
        ParameterKey=BotToken,ParameterValue=${TELEGRAM_BOT_TOKEN} \
        ParameterKey=OpenAIApiKey,ParameterValue=${OPENAI_API_KEY} \
        ParameterKey=Stage,ParameterValue=${STAGE} \
        ParameterKey=WebhookUrl,ParameterValue=${WEBHOOK_URL:-https://example.com} \
        ParameterKey=DeploymentBucket,ParameterValue=tarot-bot-deployment-$(aws sts get-caller-identity --query "Account" --output text)-$(aws configure get region)-${STAGE} \
        ParameterKey=DeploymentPackage,ParameterValue=tarot-bot/initial.zip
```

### 2. Подготовка и загрузка пакета Lambda

После создания инфраструктуры, можно подготовить и загрузить финальный пакет для Lambda-функции:

```bash
# Получаем имя функции Lambda из CloudFormation стека
FUNCTION_NAME=$(aws cloudformation describe-stacks --stack-name tarot-bot-stack-${STAGE} --query "Stacks[0].Outputs[?OutputKey=='LambdaFunction'].OutputValue" --output text)

# Получаем имя S3-бакета из CloudFormation стека
BUCKET_NAME=$(aws cloudformation describe-stacks --stack-name tarot-bot-stack-${STAGE} --query "Stacks[0].Outputs[?OutputKey=='DeploymentBucketName'].OutputValue" --output text)

# Запускаем скрипт развертывания
python deploy_to_lambda.py \
    --function-name ${FUNCTION_NAME} \
    --bucket ${BUCKET_NAME} \
    --stage ${STAGE} \
    --requirements requirements-lambda.txt
```

### 3. Проверка настройки вебхука

После развертывания можно проверить, что вебхук настроен правильно:

```bash
# Получаем URL вебхука из CloudFormation стека
WEBHOOK_URL=$(aws cloudformation describe-stacks --stack-name tarot-bot-stack-${STAGE} --query "Stacks[0].Outputs[?OutputKey=='WebhookUrl'].OutputValue" --output text)

# Проверяем настройку вебхука
python setup_webhook.py --info
```

## Структура проекта для Lambda

Проект для Lambda содержит следующие основные компоненты:

1. `lambda_function.py` - основной файл обработчика Lambda, который получает и обрабатывает запросы от Telegram API
2. `bot.py` - основная логика бота
3. `dynamo_handlers.py` - обработчики команд и сообщений Telegram
4. `dynamo_models.py` - модели DynamoDB
5. `gpt_handler.py` - интеграция с OpenAI API
6. `cloudformation-template.yaml` - шаблон CloudFormation для создания инфраструктуры
7. `deploy_to_lambda.py` - скрипт для упаковки и развертывания Lambda-функции
8. `setup_webhook.py` - скрипт для настройки вебхука
9. `requirements-lambda.txt` - файл с зависимостями для Lambda

## Отличия от локальной версии

Версия для AWS Lambda имеет несколько отличий от локальной версии:

1. Использует вебхуки вместо длительного опроса (polling)
2. Настроена для работы с бессерверной архитектурой
3. Использует AWS Parameter Store для хранения секретов
4. Не использует файловую систему для хранения временных данных (лок-файлы и т.д.)
5. Оптимизирована для быстрого холодного старта

## Мониторинг и отладка

Для мониторинга и отладки можно использовать CloudWatch Logs:

```bash
# Получаем имя группы логов Lambda-функции
LOG_GROUP="/aws/lambda/${FUNCTION_NAME}"

# Просмотр последних логов
aws logs get-log-events --log-group-name ${LOG_GROUP} --log-stream-name $(aws logs describe-log-streams --log-group-name ${LOG_GROUP} --order-by LastEventTime --descending --limit 1 --query "logStreams[0].logStreamName" --output text) --limit 100

# Мониторинг логов в реальном времени
aws logs tail ${LOG_GROUP} --follow
```

## Обновление бота

Для обновления бота после внесения изменений в код:

```bash
# Повторно запускаем скрипт развертывания
python deploy_to_lambda.py \
    --function-name ${FUNCTION_NAME} \
    --bucket ${BUCKET_NAME} \
    --stage ${STAGE} \
    --requirements requirements-lambda.txt
```

## Удаление ресурсов

Для удаления всех созданных ресурсов:

```bash
# Очищаем S3-бакет
aws s3 rm s3://${BUCKET_NAME} --recursive

# Удаляем CloudFormation стек
aws cloudformation delete-stack --stack-name tarot-bot-stack-${STAGE}
```