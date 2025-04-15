#!/bin/bash

# Улучшенный скрипт для деплоя Tarot Bot в AWS Lambda
# Создан: 15 апреля 2025 г.

set -e # Остановка скрипта при ошибке

# Цветной вывод
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Функция для вывода отформатированных сообщений
info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Функция для вывода заголовка шага
step() {
    echo ""
    echo -e "${GREEN}========== ШАГ $1: $2 ==========${NC}"
}

# Функция проверки необходимых утилит
check_dependencies() {
    step "0" "Проверка зависимостей"
    
    if ! command -v aws &> /dev/null; then
        error "AWS CLI не установлен. Пожалуйста, установите его для продолжения."
        exit 1
    fi
    
    if ! command -v pip &> /dev/null; then
        error "pip не установлен. Пожалуйста, установите его для продолжения."
        exit 1
    fi
    
    if ! command -v zip &> /dev/null; then
        error "zip не установлен. Пожалуйста, установите его для продолжения."
        exit 1
    fi
    
    success "Все необходимые утилиты установлены."
}

# Проверка параметров
STAGE=${1:-prod}
WAIT_TIME=${2:-5}
ACCOUNT_ID=${AWS_ACCOUNT_ID:-""}

# Проверка наличия переменных окружения
if [ -z "$TELEGRAM_BOT_TOKEN" ]; then
    error "TELEGRAM_BOT_TOKEN не задан. Пожалуйста, установите эту переменную окружения."
    exit 1
fi

if [ -z "$OPENAI_API_KEY" ]; then
    error "OPENAI_API_KEY не задан. Пожалуйста, установите эту переменную окружения."
    exit 1
fi

# Если ACCOUNT_ID не указан, получаем его
if [ -z "$ACCOUNT_ID" ]; then
    info "AWS_ACCOUNT_ID не установлен, получаем его..."
    ACCOUNT_ID=$(aws sts get-caller-identity --query "Account" --output text)
    if [ -z "$ACCOUNT_ID" ]; then
        error "Не удалось получить ID аккаунта AWS. Пожалуйста, проверьте настройки AWS CLI."
        exit 1
    fi
fi

# Формирование имен ресурсов
AWS_REGION=$(aws configure get region)
STACK_NAME="tarot-bot-stack-app-only-${STAGE}"
BUCKET_NAME="tarot-bot-deployment-${ACCOUNT_ID}-${AWS_REGION}-${STAGE}"
FUNCTION_NAME="tarot-bot-lambda-${STAGE}"
PACKAGE_FILE="lambda-package-${STAGE}.zip"
S3_KEY="tarot-bot/${PACKAGE_FILE}"

# Вывод информации о деплое
echo ""
echo -e "${GREEN}============================================================${NC}"
echo -e "${GREEN}            Деплой Tarot Bot в AWS Lambda                   ${NC}"
echo -e "${GREEN}============================================================${NC}"
echo -e "${BLUE}AWS Region:       ${NC}$AWS_REGION"
echo -e "${BLUE}AWS Account ID:   ${NC}$ACCOUNT_ID"
echo -e "${BLUE}Stack Name:       ${NC}$STACK_NAME"
echo -e "${BLUE}Bucket Name:      ${NC}$BUCKET_NAME"
echo -e "${BLUE}Function Name:    ${NC}$FUNCTION_NAME"
echo -e "${BLUE}Package File:     ${NC}$PACKAGE_FILE"
echo -e "${GREEN}============================================================${NC}"
echo ""

# Функция для ожидания
wait_for() {
    info "Ожидание ${WAIT_TIME} секунд..."
    sleep ${WAIT_TIME}
}

# Шаг 1: Создание S3 бакета
step "1" "Создание S3 бакета"
if ! aws s3api head-bucket --bucket ${BUCKET_NAME} 2>/dev/null; then
    info "Создание бакета ${BUCKET_NAME}..."
    if [ "$AWS_REGION" = "us-east-1" ]; then
        aws s3api create-bucket --bucket ${BUCKET_NAME}
    else
        aws s3api create-bucket --bucket ${BUCKET_NAME} --region ${AWS_REGION} \
            --create-bucket-configuration LocationConstraint=${AWS_REGION}
    fi
    success "Бакет ${BUCKET_NAME} создан успешно."
else
    info "Бакет ${BUCKET_NAME} уже существует."
fi

wait_for

# Шаг 2: Проверка и удаление существующего стека (если есть)
step "2" "Проверка существующего стека"
STACK_STATUS=$(aws cloudformation describe-stacks --stack-name ${STACK_NAME} --query "Stacks[0].StackStatus" --output text 2>/dev/null || echo "NOT_EXIST")

if [ "$STACK_STATUS" != "NOT_EXIST" ]; then
    warning "Стек ${STACK_NAME} существует со статусом ${STACK_STATUS}. Удаляем..."
    aws cloudformation delete-stack --stack-name ${STACK_NAME}
    info "Ожидание удаления стека..."
    aws cloudformation wait stack-delete-complete --stack-name ${STACK_NAME}
    success "Стек удален."
else
    info "Стек ${STACK_NAME} не существует."
fi

wait_for

# Шаг 3: Создание нового стека CloudFormation
step "3" "Создание стека CloudFormation"
info "Создание стека ${STACK_NAME}..."
aws cloudformation create-stack \
    --stack-name ${STACK_NAME} \
    --template-body file://cloudformation-template-app-only.yaml \
    --parameters \
        ParameterKey=StageName,ParameterValue=${STAGE} \
        ParameterKey=BotToken,ParameterValue=${TELEGRAM_BOT_TOKEN} \
        ParameterKey=OpenAIKey,ParameterValue=${OPENAI_API_KEY} \
    --capabilities CAPABILITY_IAM

info "Ожидание создания стека..."
aws cloudformation wait stack-create-complete --stack-name ${STACK_NAME}
success "Стек ${STACK_NAME} создан успешно."

wait_for

# Шаг 4: Получение информации о созданном стеке
step "4" "Получение информации о стеке"
LAMBDA_FUNCTION_NAME=$(aws cloudformation describe-stacks --stack-name ${STACK_NAME} \
    --query "Stacks[0].Outputs[?OutputKey=='LambdaFunctionName'].OutputValue" --output text)
API_GATEWAY_ID=$(aws cloudformation describe-stacks --stack-name ${STACK_NAME} \
    --query "Stacks[0].Outputs[?OutputKey=='ApiGatewayId'].OutputValue" --output text)
WEBHOOK_URL=$(aws cloudformation describe-stacks --stack-name ${STACK_NAME} \
    --query "Stacks[0].Outputs[?OutputKey=='WebhookUrl'].OutputValue" --output text)

info "Lambda Function: ${LAMBDA_FUNCTION_NAME}"
info "API Gateway ID:  ${API_GATEWAY_ID}"
info "Webhook URL:     ${WEBHOOK_URL}"

if [ -z "$LAMBDA_FUNCTION_NAME" ] || [ -z "$API_GATEWAY_ID" ] || [ -z "$WEBHOOK_URL" ]; then
    error "Не удалось получить информацию о стеке. Деплой прерван."
    exit 1
fi

wait_for

# Шаг 5: Создание пакета Lambda с использованием модифицированного lambda_function.py
step "5" "Создание пакета Lambda"
info "Создание временной директории для пакета..."
mkdir -p lambda_package

info "Копирование модифицированного lambda_function.py..."
cp lambda_function_fixed.py lambda_package/lambda_function.py

info "Копирование необходимых файлов проекта..."
cp -r *.py *.json lambda_package/

info "Переход в директорию lambda_package..."
cd lambda_package

info "Установка зависимостей..."
pip install -r ../requirements-lambda.txt -t . --no-cache-dir

info "Создание ZIP-архива..."
zip -r ../${PACKAGE_FILE} . >/dev/null

# Возврат в основную директорию
cd ..

info "Удаление временной директории..."
rm -rf lambda_package

success "Пакет Lambda создан: ${PACKAGE_FILE}"

# Вывод информации о размере пакета
PACKAGE_SIZE=$(du -h ${PACKAGE_FILE} | cut -f1)
info "Размер пакета: ${PACKAGE_SIZE}"

wait_for

# Шаг 6: Загрузка пакета в S3
step "6" "Загрузка пакета в S3"
info "Загрузка пакета в S3: s3://${BUCKET_NAME}/${S3_KEY}..."
aws s3 cp ${PACKAGE_FILE} s3://${BUCKET_NAME}/${S3_KEY}
success "Пакет успешно загружен в S3."

wait_for

# Шаг 7: Обновление кода Lambda
step "7" "Обновление кода Lambda"
info "Обновление кода Lambda-функции: ${LAMBDA_FUNCTION_NAME}..."
aws lambda update-function-code \
    --function-name ${LAMBDA_FUNCTION_NAME} \
    --s3-bucket ${BUCKET_NAME} \
    --s3-key ${S3_KEY} \
    --publish

success "Код Lambda-функции успешно обновлен."

wait_for

# Шаг 8: Настройка webhook для Telegram бота
step "8" "Настройка webhook для Telegram бота"
info "Настройка webhook для Telegram бота: ${WEBHOOK_URL}..."
curl -s -X POST \
    https://api.telegram.org/bot${TELEGRAM_BOT_TOKEN}/setWebhook \
    -d "url=${WEBHOOK_URL}&max_connections=40"

success "Webhook успешно настроен."

# Шаг 9: Проверка статуса webhook
step "9" "Проверка статуса webhook"
info "Получение информации о webhook..."
curl -s -X POST \
    https://api.telegram.org/bot${TELEGRAM_BOT_TOKEN}/getWebhookInfo

echo ""
echo -e "${GREEN}============================================================${NC}"
echo -e "${GREEN}            Деплой завершен успешно!                        ${NC}"
echo -e "${GREEN}============================================================${NC}"
echo -e "${BLUE}Lambda Function:  ${NC}${LAMBDA_FUNCTION_NAME}"
echo -e "${BLUE}API Gateway ID:   ${NC}${API_GATEWAY_ID}"
echo -e "${BLUE}Webhook URL:      ${NC}${WEBHOOK_URL}"
echo -e "${BLUE}Root URL:         ${NC}https://${API_GATEWAY_ID}.execute-api.${AWS_REGION}.amazonaws.com/${STAGE}/"
echo -e "${GREEN}============================================================${NC}"