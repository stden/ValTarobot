#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Скрипт для тестирования API Telegram и проверки работы бота.
Проверяет доступность API и правильность настройки токена.
"""

import os
import logging
import requests
from dotenv import load_dotenv

# Настройка логирования
logging.basicConfig(level=logging.INFO, 
                   format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Загрузка переменных окружения
load_dotenv()

def test_telegram_api():
    """Проверка API Telegram и токена бота."""
    token = os.environ.get('TELEGRAM_BOT_TOKEN')
    
    if not token:
        logger.error("Переменная окружения TELEGRAM_BOT_TOKEN не установлена")
        return False
    
    # Проверка API getMe
    url = f"https://api.telegram.org/bot{token}/getMe"
    
    try:
        response = requests.get(url, timeout=10)
        data = response.json()
        
        if response.status_code == 200 and data.get('ok') is True:
            bot_info = data.get('result', {})
            bot_id = bot_info.get('id')
            bot_name = bot_info.get('first_name')
            bot_username = bot_info.get('username')
            
            logger.info(f"✅ Успешное подключение к API Telegram")
            logger.info(f"Bot ID: {bot_id}")
            logger.info(f"Имя: {bot_name}")
            logger.info(f"Username: @{bot_username}")
            
            return True
        else:
            error_description = data.get('description', 'Неизвестная ошибка')
            logger.error(f"❌ Ошибка API Telegram: {error_description}")
            return False
            
    except requests.RequestException as e:
        logger.error(f"❌ Ошибка подключения к API Telegram: {e}")
        return False

def get_webhook_info():
    """Получение информации о настройках webhook."""
    token = os.environ.get('TELEGRAM_BOT_TOKEN')
    
    if not token:
        logger.error("Переменная окружения TELEGRAM_BOT_TOKEN не установлена")
        return
    
    # Проверка API getWebhookInfo
    url = f"https://api.telegram.org/bot{token}/getWebhookInfo"
    
    try:
        response = requests.get(url, timeout=10)
        data = response.json()
        
        if response.status_code == 200 and data.get('ok') is True:
            webhook_info = data.get('result', {})
            webhook_url = webhook_info.get('url', 'Не установлен')
            pending_updates = webhook_info.get('pending_update_count', 0)
            
            logger.info(f"Webhook URL: {webhook_url}")
            logger.info(f"Ожидающие обновления: {pending_updates}")
            
            if webhook_url:
                logger.info(f"✅ Webhook настроен")
            else:
                logger.info(f"ℹ️ Webhook не настроен, бот работает через polling")
        else:
            error_description = data.get('description', 'Неизвестная ошибка')
            logger.error(f"❌ Ошибка получения информации о webhook: {error_description}")
            
    except requests.RequestException as e:
        logger.error(f"❌ Ошибка подключения к API Telegram: {e}")

if __name__ == "__main__":
    logger.info("Проверка API Telegram...")
    if test_telegram_api():
        get_webhook_info()
    logger.info("Проверка завершена")