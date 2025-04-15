#!/bin/bash

# Скрипт для деплоя Tarot Bot в AWS Lambda с использованием AWS CLI
# Автор: AI Assistant
# Дата: 15 апреля 2025 г.

set -e  # Остановка скрипта при ошибке

# Проверка наличия необходимых утилит
if ! command -v aws &> /dev/null; then
    echo "AWS CLI не установлен. Пожалуйста, установите его для продолжения."
    exit 1
fi

# Параметры
STAGE=${1:-prod}
WAIT_TIME=${2:-5}

# Получение переменных окружения
if [ -z "$TELEGRAM_BOT_TOKEN" ]; then
    echo "TELEGRAM_BOT_TOKEN не задан. Пожалуйста, установите эту переменную окружения."
    exit 1
fi

if [ -z "$OPENAI_API_KEY" ]; then
    echo "OPENAI_API_KEY не задан. Пожалуйста, установите эту переменную окружения."
    exit 1
fi

# Формирование имен ресурсов
AWS_REGION=$(aws configure get region)
AWS_ACCOUNT_ID=$(aws sts get-caller-identity --query "Account" --output text)
STACK_NAME="tarot-bot-stack-app-only-${STAGE}"
BUCKET_NAME="tarot-bot-deployment-${AWS_ACCOUNT_ID}-${AWS_REGION}-${STAGE}"
FUNCTION_NAME="tarot-bot-lambda-${STAGE}"
PACKAGE_FILE="lambda-package-${STAGE}.zip"
S3_KEY="tarot-bot/${PACKAGE_FILE}"

echo "============================================================"
echo "Deploying Tarot Bot to AWS Lambda"
echo "============================================================"
echo "AWS Region:       $AWS_REGION"
echo "AWS Account ID:   $AWS_ACCOUNT_ID"
echo "Stack Name:       $STACK_NAME"
echo "Bucket Name:      $BUCKET_NAME"
echo "Function Name:    $FUNCTION_NAME"
echo "============================================================"

# Функция для ожидания
wait_for() {
    echo "Ожидание ${WAIT_TIME} секунд..."
    sleep ${WAIT_TIME}
}

# Шаг 1: Создание S3 бакета
echo "Шаг 1: Создание S3 бакета"
if ! aws s3api head-bucket --bucket ${BUCKET_NAME} 2>/dev/null; then
    echo "Создание бакета ${BUCKET_NAME}..."
    aws s3api create-bucket --bucket ${BUCKET_NAME} --region ${AWS_REGION} \
        --create-bucket-configuration LocationConstraint=${AWS_REGION}
else
    echo "Бакет ${BUCKET_NAME} уже существует"
fi

wait_for

# Шаг 2: Проверка и удаление существующего стека (если есть)
echo "Шаг 2: Проверка существующего стека"
STACK_STATUS=$(aws cloudformation describe-stacks --stack-name ${STACK_NAME} --query "Stacks[0].StackStatus" --output text 2>/dev/null || echo "NOT_EXIST")

if [ "$STACK_STATUS" != "NOT_EXIST" ]; then
    echo "Стек ${STACK_NAME} существует со статусом ${STACK_STATUS}. Удаляем..."
    aws cloudformation delete-stack --stack-name ${STACK_NAME}
    echo "Ожидание удаления стека..."
    aws cloudformation wait stack-delete-complete --stack-name ${STACK_NAME}
    echo "Стек удален"
else
    echo "Стек ${STACK_NAME} не существует"
fi

wait_for

# Шаг 3: Создание нового стека CloudFormation
echo "Шаг 3: Создание стека CloudFormation"
aws cloudformation create-stack \
    --stack-name ${STACK_NAME} \
    --template-body file://cloudformation-template-app-only.yaml \
    --parameters \
        ParameterKey=StageName,ParameterValue=${STAGE} \
        ParameterKey=BotToken,ParameterValue=${TELEGRAM_BOT_TOKEN} \
        ParameterKey=OpenAIKey,ParameterValue=${OPENAI_API_KEY} \
    --capabilities CAPABILITY_IAM

echo "Ожидание создания стека..."
aws cloudformation wait stack-create-complete --stack-name ${STACK_NAME}
echo "Стек создан"

wait_for

# Шаг 4: Получение информации о созданном стеке
echo "Шаг 4: Получение информации о стеке"
LAMBDA_FUNCTION_NAME=$(aws cloudformation describe-stacks --stack-name ${STACK_NAME} \
    --query "Stacks[0].Outputs[?OutputKey=='LambdaFunctionName'].OutputValue" --output text)
API_GATEWAY_ID=$(aws cloudformation describe-stacks --stack-name ${STACK_NAME} \
    --query "Stacks[0].Outputs[?OutputKey=='ApiGatewayId'].OutputValue" --output text)
WEBHOOK_URL=$(aws cloudformation describe-stacks --stack-name ${STACK_NAME} \
    --query "Stacks[0].Outputs[?OutputKey=='WebhookUrl'].OutputValue" --output text)

echo "Lambda Function: ${LAMBDA_FUNCTION_NAME}"
echo "API Gateway ID:  ${API_GATEWAY_ID}"
echo "Webhook URL:     ${WEBHOOK_URL}"

wait_for

# Шаг 5: Создание пакета Lambda с использованием модифицированного lambda_function.py
echo "Шаг 5: Создание пакета Lambda"
mkdir -p lambda_package
cp lambda_function_fixed.py lambda_package/lambda_function.py
cp -r *.py *.json lambda_package/
cd lambda_package
pip install -r ../requirements-lambda.txt -t . --no-cache-dir
zip -r ../${PACKAGE_FILE} .
cd ..
rm -rf lambda_package

wait_for

# Шаг 6: Загрузка пакета в S3
echo "Шаг 6: Загрузка пакета в S3"
aws s3 cp ${PACKAGE_FILE} s3://${BUCKET_NAME}/${S3_KEY}

wait_for

# Шаг 7: Обновление кода Lambda
echo "Шаг 7: Обновление кода Lambda"
aws lambda update-function-code \
    --function-name ${LAMBDA_FUNCTION_NAME} \
    --s3-bucket ${BUCKET_NAME} \
    --s3-key ${S3_KEY} \
    --publish

wait_for

# Шаг 8: Настройка webhook для Telegram бота
echo "Шаг 8: Настройка webhook для Telegram бота"
curl -s -X POST \
    https://api.telegram.org/bot${TELEGRAM_BOT_TOKEN}/setWebhook \
    -d "url=${WEBHOOK_URL}&max_connections=40"

# Шаг 9: Проверка статуса webhook
echo "Шаг 9: Проверка статуса webhook"
curl -s -X POST \
    https://api.telegram.org/bot${TELEGRAM_BOT_TOKEN}/getWebhookInfo

echo ""
echo "============================================================"
echo "Деплой завершен успешно!"
echo "Lambda Function:  ${LAMBDA_FUNCTION_NAME}"
echo "API Gateway ID:   ${API_GATEWAY_ID}"
echo "Webhook URL:      ${WEBHOOK_URL}"
echo "Root URL:         https://${API_GATEWAY_ID}.execute-api.${AWS_REGION}.amazonaws.com/${STAGE}/"
echo "============================================================"