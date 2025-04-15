#!/bin/bash

# Скрипт для развертывания Tarot Bot на Amazon Lightsail

# Настройки по умолчанию
INSTANCE_NAME="tarot-bot"
BLUEPRINT_ID="ubuntu_20_04"
BUNDLE_ID="nano_2_0"
REGION="eu-north-1"
AVAILABILITY_ZONE="${REGION}a"
USER_DATA_FILE="lightsail-user-data.sh"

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

# Функция для создания ключевой пары
create_key_pair() {
  log "Создание ключевой пары $INSTANCE_NAME"
  
  # Проверяем, существует ли ключевая пара
  if aws lightsail get-key-pair --key-pair-name "$INSTANCE_NAME" --region "$REGION" &> /dev/null; then
    warn "Ключевая пара $INSTANCE_NAME уже существует"
    return 0
  fi
  
  # Создаем ключевую пару
  aws lightsail create-key-pair \
    --key-pair-name "$INSTANCE_NAME" \
    --region "$REGION" \
    --query 'privateKeyBase64' \
    --output text > "${INSTANCE_NAME}.pem"
  
  # Проверяем успешность создания
  if [ $? -ne 0 ]; then
    error "Не удалось создать ключевую пару"
    return 1
  fi
  
  # Устанавливаем правильные права доступа к файлу
  chmod 600 "${INSTANCE_NAME}.pem"
  
  log "Ключевая пара создана и сохранена в ${INSTANCE_NAME}.pem"
  return 0
}

# Функция для создания инстанса Lightsail
create_instance() {
  log "Создание инстанса Lightsail $INSTANCE_NAME"
  
  # Проверяем, существует ли инстанс
  if aws lightsail get-instance --instance-name "$INSTANCE_NAME" --region "$REGION" &> /dev/null; then
    warn "Инстанс $INSTANCE_NAME уже существует"
    return 0
  fi
  
  # Проверяем, существует ли файл с пользовательскими данными
  if [ ! -f "$USER_DATA_FILE" ]; then
    error "Файл с пользовательскими данными $USER_DATA_FILE не найден"
    return 1
  fi
  
  # Кодируем пользовательские данные в base64
  USER_DATA_BASE64=$(base64 -w0 "$USER_DATA_FILE")
  
  # Создаем инстанс
  aws lightsail create-instances \
    --instance-names "$INSTANCE_NAME" \
    --availability-zone "$AVAILABILITY_ZONE" \
    --blueprint-id "$BLUEPRINT_ID" \
    --bundle-id "$BUNDLE_ID" \
    --key-pair-name "$INSTANCE_NAME" \
    --user-data "$USER_DATA_BASE64" \
    --region "$REGION"
  
  # Проверяем успешность создания
  if [ $? -ne 0 ]; then
    error "Не удалось создать инстанс"
    return 1
  fi
  
  log "Инстанс $INSTANCE_NAME создан"
  return 0
}

# Функция для ожидания запуска инстанса
wait_for_instance() {
  log "Ожидание запуска инстанса $INSTANCE_NAME"
  
  # Ожидаем, пока инстанс будет в состоянии 'running'
  local attempts=0
  local max_attempts=30
  local state=""
  
  while [ $attempts -lt $max_attempts ]; do
    state=$(aws lightsail get-instance \
      --instance-name "$INSTANCE_NAME" \
      --region "$REGION" \
      --query 'instance.state.name' \
      --output text)
    
    if [ "$state" == "running" ]; then
      log "Инстанс $INSTANCE_NAME запущен"
      return 0
    fi
    
    log "Инстанс $INSTANCE_NAME в состоянии: $state. Ожидание... ($((attempts + 1))/$max_attempts)"
    attempts=$((attempts + 1))
    sleep 10
  done
  
  error "Инстанс $INSTANCE_NAME не запустился после $max_attempts попыток"
  return 1
}

# Функция для открытия портов
open_ports() {
  log "Открытие портов для инстанса $INSTANCE_NAME"
  
  # Открываем порт 80 (HTTP)
  aws lightsail open-instance-public-ports \
    --instance-name "$INSTANCE_NAME" \
    --port-info fromPort=80,toPort=80,protocol=TCP \
    --region "$REGION"
  
  # Проверяем успешность открытия портов
  if [ $? -ne 0 ]; then
    error "Не удалось открыть порт 80"
    return 1
  fi
  
  # Открываем порт 443 (HTTPS)
  aws lightsail open-instance-public-ports \
    --instance-name "$INSTANCE_NAME" \
    --port-info fromPort=443,toPort=443,protocol=TCP \
    --region "$REGION"
  
  # Проверяем успешность открытия портов
  if [ $? -ne 0 ]; then
    error "Не удалось открыть порт 443"
    return 1
  }
  
  log "Порты 80 и 443 открыты для инстанса $INSTANCE_NAME"
  return 0
}

# Функция для получения IP-адреса инстанса
get_instance_ip() {
  log "Получение IP-адреса инстанса $INSTANCE_NAME"
  
  local ip=$(aws lightsail get-instance \
    --instance-name "$INSTANCE_NAME" \
    --region "$REGION" \
    --query 'instance.publicIpAddress' \
    --output text)
  
  # Проверяем успешность получения IP-адреса
  if [ -z "$ip" ]; then
    error "Не удалось получить IP-адрес инстанса"
    return 1
  fi
  
  log "IP-адрес инстанса $INSTANCE_NAME: $ip"
  echo "$ip"
  return 0
}

# Функция для копирования файлов на инстанс
copy_files() {
  log "Создание архива с файлами проекта"
  
  # Создаем архив с файлами проекта
  zip -r tarot-bot.zip \
    compose.yaml \
    Dockerfile.bot \
    Dockerfile.admin \
    .env.example \
    requirements-lightsail.txt \
    main.py \
    bot.py \
    config.py \
    dynamo_models.py \
    dynamo_tarot_data.py \
    dynamo_bot_texts.py \
    dynamo_buttons.py \
    dynamo_handlers.py \
    complex_reading_handler.py \
    gpt_handler.py \
    default_bot_texts.json \
    templates \
    static \
    fastapi_app.py \
    nginx
  
  # Проверяем успешность создания архива
  if [ $? -ne 0 ]; then
    error "Не удалось создать архив с файлами проекта"
    return 1
  fi
  
  log "Архив успешно создан"
  
  # Получаем IP-адрес инстанса
  local ip=$(get_instance_ip)
  if [ -z "$ip" ]; then
    return 1
  fi
  
  log "Копирование файлов на инстанс $INSTANCE_NAME"
  
  # Копируем архив на инстанс
  scp -i "${INSTANCE_NAME}.pem" -o StrictHostKeyChecking=no \
    tarot-bot.zip "ubuntu@${ip}:/home/ubuntu/"
  
  # Проверяем успешность копирования
  if [ $? -ne 0 ]; then
    error "Не удалось скопировать файлы на инстанс"
    return 1
  fi
  
  log "Файлы успешно скопированы на инстанс"
  
  # Распаковываем архив на инстансе
  ssh -i "${INSTANCE_NAME}.pem" -o StrictHostKeyChecking=no "ubuntu@${ip}" \
    "cd /home/ubuntu && unzip -o tarot-bot.zip && rm tarot-bot.zip"
  
  # Проверяем успешность распаковки
  if [ $? -ne 0 ]; then
    error "Не удалось распаковать архив на инстансе"
    return 1
  fi
  
  log "Архив успешно распакован на инстансе"
  return 0
}

# Функция для настройки инстанса
setup_instance() {
  log "Настройка инстанса $INSTANCE_NAME"
  
  # Получаем IP-адрес инстанса
  local ip=$(get_instance_ip)
  if [ -z "$ip" ]; then
    return 1
  fi
  
  # Запускаем Docker Compose на инстансе
  ssh -i "${INSTANCE_NAME}.pem" -o StrictHostKeyChecking=no "ubuntu@${ip}" \
    "cd /home/ubuntu && docker-compose up -d"
  
  # Проверяем успешность запуска
  if [ $? -ne 0 ]; then
    error "Не удалось запустить Docker Compose на инстансе"
    return 1
  fi
  
  log "Docker Compose успешно запущен на инстансе"
  return 0
}

# Основная функция
main() {
  log "Начало развертывания Tarot Bot на Amazon Lightsail"
  
  # Создаем ключевую пару
  create_key_pair || return 1
  
  # Создаем инстанс
  create_instance || return 1
  
  # Ожидаем запуска инстанса
  wait_for_instance || return 1
  
  # Открываем порты
  open_ports || return 1
  
  # Копируем файлы на инстанс
  copy_files || return 1
  
  # Настраиваем инстанс
  setup_instance || return 1
  
  # Получаем IP-адрес инстанса
  local ip=$(get_instance_ip)
  if [ -z "$ip" ]; then
    return 1
  fi
  
  # Выводим информацию о развертывании
  echo -e "\n${GREEN}=== Развертывание успешно завершено ===${NC}"
  echo -e "${GREEN}Инстанс:${NC} $INSTANCE_NAME"
  echo -e "${GREEN}IP-адрес:${NC} $ip"
  echo -e "${GREEN}Административный интерфейс:${NC} http://$ip/"
  echo -e "${GREEN}Ключевая пара:${NC} ${INSTANCE_NAME}.pem"
  echo -e "${GREEN}Для подключения к инстансу используйте команду:${NC}"
  echo -e "ssh -i ${INSTANCE_NAME}.pem ubuntu@$ip"
}

# Проверяем наличие AWS CLI
if ! command -v aws &> /dev/null; then
  error "AWS CLI не установлен. Установите его с помощью команды: pip install awscli"
  exit 1
fi

# Запускаем основную функцию
main
exit_code=$?

if [ $exit_code -ne 0 ]; then
  error "Развертывание завершилось с ошибкой"
  exit 1
fi

exit 0