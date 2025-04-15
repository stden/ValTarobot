"""
Скрипт для настройки вебхука Telegram-бота для работы с AWS Lambda.
"""
import argparse
import logging
import requests
import os
import json
from config import BOT_TOKEN

# Настройка логирования
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)
logger = logging.getLogger(__name__)

def set_webhook(webhook_url, allowed_updates=None, certificate=None):
    """
    Устанавливает вебхук для Telegram-бота.
    
    Args:
        webhook_url: URL вебхука (эндпоинт API Gateway)
        allowed_updates: Список разрешенных типов обновлений
        certificate: Путь к SSL-сертификату, если используется самоподписанный сертификат
    """
    if not BOT_TOKEN:
        logger.error("Токен бота не найден. Установите переменную окружения TELEGRAM_BOT_TOKEN.")
        return False
    
    if not webhook_url:
        logger.error("URL вебхука не указан.")
        return False
    
    # URL для установки вебхука
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/setWebhook"
    
    # Подготавливаем параметры запроса
    params = {"url": webhook_url}
    
    # Если указаны разрешенные типы обновлений
    if allowed_updates:
        params["allowed_updates"] = json.dumps(allowed_updates)
    
    # Подготавливаем файлы, если используется сертификат
    files = None
    if certificate:
        files = {"certificate": (certificate, open(certificate, "rb"))}
    
    try:
        # Отправляем запрос на установку вебхука
        response = requests.post(url, data=params, files=files)
        
        # Проверяем ответ
        if response.status_code == 200 and response.json().get("ok"):
            logger.info(f"Вебхук успешно установлен на {webhook_url}")
            return True
        else:
            logger.error(f"Ошибка при установке вебхука: {response.json()}")
            return False
    except Exception as e:
        logger.error(f"Ошибка при отправке запроса: {e}")
        return False

def get_webhook_info():
    """
    Получает информацию о текущем вебхуке.
    """
    if not BOT_TOKEN:
        logger.error("Токен бота не найден. Установите переменную окружения TELEGRAM_BOT_TOKEN.")
        return None
    
    # URL для получения информации о вебхуке
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/getWebhookInfo"
    
    try:
        # Отправляем запрос
        response = requests.get(url)
        
        # Проверяем ответ
        if response.status_code == 200 and response.json().get("ok"):
            webhook_info = response.json().get("result")
            logger.info(f"Текущий вебхук: {webhook_info}")
            return webhook_info
        else:
            logger.error(f"Ошибка при получении информации о вебхуке: {response.json()}")
            return None
    except Exception as e:
        logger.error(f"Ошибка при отправке запроса: {e}")
        return None

def delete_webhook():
    """
    Удаляет текущий вебхук.
    """
    if not BOT_TOKEN:
        logger.error("Токен бота не найден. Установите переменную окружения TELEGRAM_BOT_TOKEN.")
        return False
    
    # URL для удаления вебхука
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/deleteWebhook"
    
    try:
        # Отправляем запрос
        response = requests.get(url)
        
        # Проверяем ответ
        if response.status_code == 200 and response.json().get("ok"):
            logger.info("Вебхук успешно удален")
            return True
        else:
            logger.error(f"Ошибка при удалении вебхука: {response.json()}")
            return False
    except Exception as e:
        logger.error(f"Ошибка при отправке запроса: {e}")
        return False

def main():
    """
    Основная функция скрипта.
    """
    # Парсим аргументы командной строки
    parser = argparse.ArgumentParser(description="Настройка вебхука Telegram-бота")
    
    # Добавляем группу взаимоисключающих аргументов
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--set", dest="webhook_url", help="URL для установки вебхука")
    group.add_argument("--info", action="store_true", help="Получить информацию о текущем вебхуке")
    group.add_argument("--delete", action="store_true", help="Удалить текущий вебхук")
    
    # Дополнительные аргументы
    parser.add_argument("--cert", dest="certificate", help="Путь к SSL-сертификату")
    parser.add_argument("--allowed-updates", dest="allowed_updates", nargs="+",
                        help="Список разрешенных типов обновлений")
    
    # Парсим аргументы
    args = parser.parse_args()
    
    # Обрабатываем аргументы
    if args.webhook_url:
        set_webhook(args.webhook_url, args.allowed_updates, args.certificate)
    elif args.info:
        get_webhook_info()
    elif args.delete:
        delete_webhook()

if __name__ == "__main__":
    main()