#!/bin/bash

# Скрипт для развертывания приложения в AWS Elastic Beanstalk
# Требуется установленный AWS CLI и EB CLI

# Цвета для вывода
GREEN='\033[0;32m'
BLUE='\033[0;34m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Функции для вывода
info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

# Проверка наличия AWS CLI и EB CLI
if ! command -v aws &> /dev/null; then
    error "AWS CLI не установлен. Пожалуйста, установите его."
    exit 1
fi

if ! command -v eb &> /dev/null; then
    info "EB CLI не установлен. Устанавливаем..."
    pip install awsebcli
    
    if ! command -v eb &> /dev/null; then
        error "Не удалось установить EB CLI."
        exit 1
    fi
fi

# Проверка наличия переменных окружения
if [ -z "$TELEGRAM_BOT_TOKEN" ]; then
    error "TELEGRAM_BOT_TOKEN не задан. Пожалуйста, установите эту переменную окружения."
    exit 1
fi

if [ -z "$OPENAI_API_KEY" ]; then
    error "OPENAI_API_KEY не задан. Пожалуйста, установите эту переменную окружения."
    exit 1
fi

# Параметры Elastic Beanstalk
EB_APP_NAME="tarot-bot-app"
EB_ENV_NAME="tarot-bot-env"
EB_PLATFORM="Python 3.11"
EB_REGION=${AWS_REGION:-"eu-north-1"}

# Создание архива для деплоя
info "Создание архива для деплоя..."
APP_VERSION=$(date +%Y%m%d%H%M%S)
ZIP_FILE="tarot-bot-${APP_VERSION}.zip"

# Исключаем ненужные файлы
if [ ! -f .ebignore ]; then
    cat > .ebignore << EOL
.git/
.gitignore
.env
__pycache__/
*.pyc
*.pyo
*.pyd
*.so
*.log
lambda_package/
*.zip
venv/
.pytest_cache/
EOL
    success "Создан файл .ebignore"
fi

# Инициализация Elastic Beanstalk (если необходимо)
if [ ! -d .elasticbeanstalk ]; then
    info "Инициализация Elastic Beanstalk..."
    eb init "$EB_APP_NAME" --region "$EB_REGION" --platform "$EB_PLATFORM"
    
    if [ $? -ne 0 ]; then
        error "Не удалось инициализировать Elastic Beanstalk."
        exit 1
    fi
    
    success "Elastic Beanstalk инициализирован."
else
    info "Elastic Beanstalk уже инициализирован."
fi

# Проверка наличия окружения
EB_ENV_EXISTS=$(eb list | grep "$EB_ENV_NAME" || echo "")

if [ -z "$EB_ENV_EXISTS" ]; then
    info "Создание нового окружения $EB_ENV_NAME..."
    eb create "$EB_ENV_NAME" \
        --region "$EB_REGION" \
        --instance-type t3.micro \
        --elb-type application \
        --envvars "TELEGRAM_BOT_TOKEN=$TELEGRAM_BOT_TOKEN,OPENAI_API_KEY=$OPENAI_API_KEY,USE_DYNAMODB=True,APP_REGION=$EB_REGION"
    
    if [ $? -ne 0 ]; then
        error "Не удалось создать окружение Elastic Beanstalk."
        exit 1
    fi
    
    success "Окружение $EB_ENV_NAME создано."
else
    info "Окружение $EB_ENV_NAME уже существует."
    
    # Обновляем переменные окружения
    info "Обновление переменных окружения..."
    eb setenv TELEGRAM_BOT_TOKEN="$TELEGRAM_BOT_TOKEN" \
              OPENAI_API_KEY="$OPENAI_API_KEY" \
              USE_DYNAMODB="True" \
              APP_REGION="$EB_REGION"
    
    if [ $? -ne 0 ]; then
        error "Не удалось обновить переменные окружения."
        exit 1
    fi
    
    success "Переменные окружения обновлены."
fi

# Развертывание приложения
info "Развертывание приложения в $EB_ENV_NAME..."
eb deploy "$EB_ENV_NAME"

if [ $? -ne 0 ]; then
    error "Не удалось развернуть приложение."
    exit 1
fi

success "Приложение успешно развернуто в Elastic Beanstalk!"

# Получение URL приложения
APP_URL=$(eb status "$EB_ENV_NAME" | grep "CNAME" | awk -F': ' '{print $2}')

echo -e "${GREEN}============================================================${NC}"
echo -e "${GREEN}            Деплой завершен успешно!                        ${NC}"
echo -e "${GREEN}============================================================${NC}"
echo -e "${BLUE}Приложение доступно по адресу:${NC} http://$APP_URL"
echo -e "${BLUE}Административный интерфейс:${NC} http://$APP_URL/admin"
echo -e "${GREEN}============================================================${NC}"