#!/bin/bash

# Скрипт для управления DynamoDB: экспорт, проверка, восстановление

# Цвета для вывода
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# Функция для вывода сообщений
log() {
  echo -e "${GREEN}[INFO]${NC} $1"
}

warn() {
  echo -e "${YELLOW}[WARN]${NC} $1"
}

error() {
  echo -e "${RED}[ERROR]${NC} $1"
}

# Функция для проверки наличия переменных окружения AWS
check_aws_env() {
  log "Проверка переменных окружения AWS..."
  
  if [ -z "$AWS_ACCESS_KEY_ID" ]; then
    warn "Переменная окружения AWS_ACCESS_KEY_ID не установлена."
    return 1
  fi
  
  if [ -z "$AWS_SECRET_ACCESS_KEY" ]; then
    warn "Переменная окружения AWS_SECRET_ACCESS_KEY не установлена."
    return 1
  fi
  
  log "Переменные окружения AWS установлены."
  return 0
}

# Функция для экспорта таблиц DynamoDB
export_tables() {
  log "Запуск экспорта таблиц DynamoDB..."
  
  # Проверяем наличие переменных окружения AWS
  check_aws_env || {
    error "Невозможно выполнить экспорт таблиц: отсутствуют переменные окружения AWS."
    return 1
  }
  
  # Проверяем наличие скрипта
  if [ ! -f dump_dynamodb.py ]; then
    error "Скрипт dump_dynamodb.py не найден."
    return 1
  }
  
  # Запускаем скрипт
  log "Запуск скрипта dump_dynamodb.py..."
  python dump_dynamodb.py
  
  return $?
}

# Функция для проверки таблиц DynamoDB
check_tables() {
  log "Запуск проверки таблиц DynamoDB..."
  
  # Проверяем наличие переменных окружения AWS
  check_aws_env || {
    error "Невозможно выполнить проверку таблиц: отсутствуют переменные окружения AWS."
    return 1
  }
  
  # Проверяем наличие скрипта
  if [ ! -f check_dynamodb_tables.py ]; then
    error "Скрипт check_dynamodb_tables.py не найден."
    return 1
  }
  
  # Запускаем скрипт
  log "Запуск скрипта check_dynamodb_tables.py..."
  python check_dynamodb_tables.py
  
  return $?
}

# Функция для восстановления таблиц DynamoDB
restore_tables() {
  log "Запуск восстановления таблиц DynamoDB..."
  
  # Проверяем наличие аргумента с путем к директории с дампом
  if [ -z "$1" ]; then
    error "Не указан путь к директории с дампом."
    echo "Использование: $0 restore <путь_к_директории_с_дампом>"
    return 1
  fi
  
  # Проверяем наличие переменных окружения AWS
  check_aws_env || {
    error "Невозможно выполнить восстановление таблиц: отсутствуют переменные окружения AWS."
    return 1
  }
  
  # Проверяем наличие скрипта
  if [ ! -f restore_dynamodb.py ]; then
    error "Скрипт restore_dynamodb.py не найден."
    return 1
  }
  
  # Запускаем скрипт
  log "Запуск скрипта restore_dynamodb.py..."
  python restore_dynamodb.py --dump-dir "$1"
  
  return $?
}

# Функция для вывода справки
show_help() {
  echo "Скрипт для управления DynamoDB: экспорт, проверка, восстановление"
  echo ""
  echo "Использование: $0 <команда> [аргументы]"
  echo ""
  echo "Команды:"
  echo "  export                Экспорт таблиц DynamoDB в JSON-файлы"
  echo "  check                 Проверка таблиц DynamoDB"
  echo "  restore <директория>  Восстановление таблиц DynamoDB из JSON-файлов"
  echo "  help                  Вывод этой справки"
  echo ""
  echo "Примеры:"
  echo "  $0 export                                  # Экспорт всех таблиц"
  echo "  $0 check                                   # Проверка всех таблиц"
  echo "  $0 restore dynamodb_dumps/20250416_123456 # Восстановление из указанной директории"
  echo ""
}

# Установка переменных окружения AWS, если они не установлены
if [ -z "$AWS_ACCESS_KEY_ID" ] || [ -z "$AWS_SECRET_ACCESS_KEY" ]; then
  warn "Переменные окружения AWS не установлены."
  
  # Запрашиваем переменные окружения AWS
  if [ -z "$AWS_ACCESS_KEY_ID" ]; then
    read -p "Введите AWS_ACCESS_KEY_ID: " AWS_ACCESS_KEY_ID
    export AWS_ACCESS_KEY_ID="$AWS_ACCESS_KEY_ID"
  fi
  
  if [ -z "$AWS_SECRET_ACCESS_KEY" ]; then
    read -p "Введите AWS_SECRET_ACCESS_KEY: " AWS_SECRET_ACCESS_KEY
    export AWS_SECRET_ACCESS_KEY="$AWS_SECRET_ACCESS_KEY"
  fi
  
  if [ -z "$AWS_REGION" ]; then
    read -p "Введите AWS_REGION (по умолчанию: eu-north-1): " AWS_REGION
    if [ -z "$AWS_REGION" ]; then
      AWS_REGION="eu-north-1"
    fi
    export AWS_REGION="$AWS_REGION"
  fi
  
  if [ -z "$DYNAMODB_TABLE_PREFIX" ]; then
    read -p "Введите DYNAMODB_TABLE_PREFIX (по умолчанию: Tarot-): " DYNAMODB_TABLE_PREFIX
    if [ -z "$DYNAMODB_TABLE_PREFIX" ]; then
      DYNAMODB_TABLE_PREFIX="Tarot-"
    fi
    export DYNAMODB_TABLE_PREFIX="$DYNAMODB_TABLE_PREFIX"
  fi
fi

# Обработка команд
case "$1" in
  export)
    export_tables
    ;;
  check)
    check_tables
    ;;
  restore)
    restore_tables "$2"
    ;;
  help)
    show_help
    ;;
  *)
    echo "Неизвестная команда: $1"
    show_help
    exit 1
    ;;
esac

exit $?