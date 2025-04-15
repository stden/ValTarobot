# Руководство по деплою Tarot Bot в AWS Lambda

## Обзор

Это руководство описывает процесс развертывания Tarot Bot в AWS Lambda с использованием API Gateway для обработки webhook-запросов от Telegram.

## Предварительные требования

1. AWS CLI установлен и настроен с соответствующими правами доступа
2. Python 3.9+ установлен
3. Токен Telegram бота (получается от @BotFather)
4. API ключ OpenAI
5. Установленные зависимости из requirements-lambda.txt
6. Доступ к AWS:
   - Lambda
   - API Gateway
   - S3
   - CloudFormation
   - DynamoDB

## Шаги деплоя

### 1. Инициализация базы данных DynamoDB

Прежде чем выполнять деплой, убедитесь, что ваши таблицы DynamoDB созданы и заполнены:

```bash
python init_dynamodb_data.py --all
```

### 2. Полный автоматический деплой

Для полного автоматического деплоя используйте скрипт `deploy_lambda_and_setup_webhook.py`:

```bash
export TELEGRAM_BOT_TOKEN=your_telegram_bot_token
export OPENAI_API_KEY=your_openai_api_key
python deploy_lambda_and_setup_webhook.py --stage prod
```

Этот скрипт выполнит все необходимые шаги:
- Создание S3 бакета для хранения кода Lambda
- Создание CloudFormation стека с Lambda и API Gateway
- Создание и загрузка пакета Lambda
- Обновление кода Lambda-функции
- Настройка webhook для бота

### 3. Пошаговый деплой (ручной)

Если вы предпочитаете контролировать каждый шаг деплоя, выполните следующие команды:

#### 3.1. Создание S3 бакета

```bash
export STAGE=prod
export AWS_REGION=$(aws configure get region)
export AWS_ACCOUNT_ID=$(aws sts get-caller-identity --query "Account" --output text)
export BUCKET_NAME=tarot-bot-deployment-${AWS_ACCOUNT_ID}-${AWS_REGION}-${STAGE}

aws s3api create-bucket --bucket $BUCKET_NAME --region $AWS_REGION \
  --create-bucket-configuration LocationConstraint=$AWS_REGION
```

#### 3.2. Создание CloudFormation стека

```bash
aws cloudformation create-stack \
  --stack-name tarot-bot-stack-app-only-${STAGE} \
  --template-body file://cloudformation-template-app-only.yaml \
  --parameters \
    ParameterKey=StageName,ParameterValue=${STAGE} \
    ParameterKey=BotToken,ParameterValue=${TELEGRAM_BOT_TOKEN} \
    ParameterKey=OpenAIKey,ParameterValue=${OPENAI_API_KEY} \
  --capabilities CAPABILITY_IAM

# Ожидаем создания стека
aws cloudformation wait stack-create-complete --stack-name tarot-bot-stack-app-only-${STAGE}
```

#### 3.3. Получение данных стека

```bash
export FUNCTION_NAME=$(aws cloudformation describe-stacks --stack-name tarot-bot-stack-app-only-${STAGE} \
  --query "Stacks[0].Outputs[?OutputKey=='LambdaFunctionName'].OutputValue" --output text)

export API_ID=$(aws cloudformation describe-stacks --stack-name tarot-bot-stack-app-only-${STAGE} \
  --query "Stacks[0].Outputs[?OutputKey=='ApiGatewayId'].OutputValue" --output text)

export WEBHOOK_URL=$(aws cloudformation describe-stacks --stack-name tarot-bot-stack-app-only-${STAGE} \
  --query "Stacks[0].Outputs[?OutputKey=='WebhookUrl'].OutputValue" --output text)

echo "Function Name: $FUNCTION_NAME"
echo "API Gateway ID: $API_ID"
echo "Webhook URL: $WEBHOOK_URL"
```

#### 3.4. Создание пакета Lambda

```bash
python deploy_lambda_fixed.py --function-name $FUNCTION_NAME --stage $STAGE \
  --output lambda-package-${STAGE}.zip --package-only
```

#### 3.5. Загрузка пакета в S3

```bash
aws s3 cp lambda-package-${STAGE}.zip s3://${BUCKET_NAME}/tarot-bot/lambda-package-${STAGE}.zip
```

#### 3.6. Обновление кода Lambda

```bash
aws lambda update-function-code \
  --function-name $FUNCTION_NAME \
  --s3-bucket $BUCKET_NAME \
  --s3-key tarot-bot/lambda-package-${STAGE}.zip \
  --publish
```

#### 3.7. Настройка webhook

```bash
curl -X POST \
  https://api.telegram.org/bot${TELEGRAM_BOT_TOKEN}/setWebhook \
  -d "url=${WEBHOOK_URL}&max_connections=40"
```

### 4. Проверка деплоя

Чтобы проверить статус webhook:

```bash
curl -X POST https://api.telegram.org/bot${TELEGRAM_BOT_TOKEN}/getWebhookInfo
```

Чтобы проверить работоспособность API Gateway:

```bash
curl -v https://${API_ID}.execute-api.${AWS_REGION}.amazonaws.com/${STAGE}/
```

## Устранение неполадок

### Проверка логов Lambda

Для просмотра логов Lambda функции:

```bash
python lambda_logs.py --region $AWS_REGION get --function $FUNCTION_NAME --hours 1
```

Для анализа логов:

```bash
python lambda_logs.py --region $AWS_REGION analyze --function $FUNCTION_NAME --hours 24
```

### Создание дашборда логов

```bash
python lambda_logs_dashboard.py --region $AWS_REGION --functions $FUNCTION_NAME --hours 24 --output lambda_reports
```

### Обновление переменных окружения Lambda

Чтобы обновить переменные окружения Lambda:

```bash
aws lambda update-function-configuration \
  --function-name $FUNCTION_NAME \
  --environment "Variables={TELEGRAM_BOT_TOKEN=$TELEGRAM_BOT_TOKEN,OPENAI_API_KEY=$OPENAI_API_KEY,APP_REGION=$AWS_REGION,STAGE=$STAGE}"
```

## Важные замечания

1. AWS Lambda имеет ограничения на использование зарезервированных имен переменных окружения. В частности, `AWS_REGION` является зарезервированной переменной. Вместо нее используйте `APP_REGION`.

2. Для разработки и тестирования можно использовать локальное выполнение скрипта `main.py`, который запустит бота в режиме опроса (polling).

3. При изменении кода не забудьте повторно создать пакет Lambda и обновить код функции.

4. Максимальное время выполнения Lambda ограничено 30 секундами. Убедитесь, что ваши обработчики не превышают это ограничение.

5. Для мониторинга и оповещений рекомендуется настроить CloudWatch Alarms для Lambda функции.

6. В продакшн-среде рекомендуется настроить AWS SSM Parameter Store для хранения секретов и токенов.