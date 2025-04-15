#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Скрипт для настройки webhook Telegram бота.
Устанавливает webhook URL для бота, используя API Telegram.
"""

import os
import sys
import logging
import argparse
import requests
from dotenv import load_dotenv

# Настройка логирования
logging.basicConfig(level=logging.INFO, 
                   format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def get_webhook_info(token):
    """
    Получает информацию о текущем webhook.
    
    Args:
        token: Токен Telegram бота
        
    Returns:
        dict: Информация о webhook или None в случае ошибки
    """
    url = f"https://api.telegram.org/bot{token}/getWebhookInfo"
    
    try:
        response = requests.get(url, timeout=10)
        data = response.json()
        
        if response.status_code == 200 and data.get('ok') is True:
            return data.get('result', {})
        else:
            error_description = data.get('description', 'Неизвестная ошибка')
            logger.error(f"Ошибка получения информации о webhook: {error_description}")
            return None
            
    except requests.RequestException as e:
        logger.error(f"Ошибка подключения к API Telegram: {e}")
        return None

def set_webhook(token, webhook_url, max_connections=40, drop_pending_updates=True):
    """
    Устанавливает webhook для бота.
    
    Args:
        token: Токен Telegram бота
        webhook_url: URL для webhook
        max_connections: Максимальное количество соединений
        drop_pending_updates: Удалять ли ожидающие обновления
        
    Returns:
        bool: True, если webhook успешно установлен, иначе False
    """
    url = f"https://api.telegram.org/bot{token}/setWebhook"
    
    params = {
        'url': webhook_url,
        'max_connections': max_connections,
        'drop_pending_updates': drop_pending_updates
    }
    
    try:
        response = requests.post(url, data=params, timeout=10)
        data = response.json()
        
        if response.status_code == 200 and data.get('ok') is True:
            logger.info(f"Webhook успешно установлен: {webhook_url}")
            return True
        else:
            error_description = data.get('description', 'Неизвестная ошибка')
            logger.error(f"Ошибка установки webhook: {error_description}")
            return False
            
    except requests.RequestException as e:
        logger.error(f"Ошибка подключения к API Telegram: {e}")
        return False

def delete_webhook(token, drop_pending_updates=True):
    """
    Удаляет webhook для бота.
    
    Args:
        token: Токен Telegram бота
        drop_pending_updates: Удалять ли ожидающие обновления
        
    Returns:
        bool: True, если webhook успешно удален, иначе False
    """
    url = f"https://api.telegram.org/bot{token}/deleteWebhook"
    
    params = {
        'drop_pending_updates': drop_pending_updates
    }
    
    try:
        response = requests.post(url, data=params, timeout=10)
        data = response.json()
        
        if response.status_code == 200 and data.get('ok') is True:
            logger.info("Webhook успешно удален")
            return True
        else:
            error_description = data.get('description', 'Неизвестная ошибка')
            logger.error(f"Ошибка удаления webhook: {error_description}")
            return False
            
    except requests.RequestException as e:
        logger.error(f"Ошибка подключения к API Telegram: {e}")
        return False

def main():
    """Основная функция скрипта."""
    parser = argparse.ArgumentParser(description="Настройка webhook для Telegram бота")
    parser.add_argument("--url", type=str, help="URL для webhook")
    parser.add_argument("--info", action="store_true", help="Получить информацию о текущем webhook")
    parser.add_argument("--delete", action="store_true", help="Удалить текущий webhook")
    
    args = parser.parse_args()
    
    # Загрузка переменных окружения
    load_dotenv()
    
    token = os.environ.get('TELEGRAM_BOT_TOKEN')
    
    if not token:
        logger.error("Переменная окружения TELEGRAM_BOT_TOKEN не установлена")
        sys.exit(1)
    
    # Проверка API бота
    bot_info_url = f"https://api.telegram.org/bot{token}/getMe"
    try:
        response = requests.get(bot_info_url, timeout=10)
        data = response.json()
        
        if response.status_code == 200 and data.get('ok') is True:
            bot_info = data.get('result', {})
            bot_id = bot_info.get('id')
            bot_name = bot_info.get('first_name')
            bot_username = bot_info.get('username')
            
            logger.info(f"✅ Бот: {bot_name} (@{bot_username}), ID: {bot_id}")
        else:
            error_description = data.get('description', 'Неизвестная ошибка')
            logger.error(f"❌ Ошибка API Telegram: {error_description}")
            sys.exit(1)
            
    except requests.RequestException as e:
        logger.error(f"❌ Ошибка подключения к API Telegram: {e}")
        sys.exit(1)
    
    # Получение информации о webhook
    if args.info:
        webhook_info = get_webhook_info(token)
        
        if webhook_info:
            webhook_url = webhook_info.get('url', 'Не установлен')
            pending_updates = webhook_info.get('pending_update_count', 0)
            
            logger.info(f"Webhook URL: {webhook_url}")
            logger.info(f"Ожидающие обновления: {pending_updates}")
            
            if webhook_url:
                logger.info("✅ Webhook настроен")
            else:
                logger.info("ℹ️ Webhook не настроен, бот работает через polling")
        
        return
    
    # Удаление webhook
    if args.delete:
        if delete_webhook(token):
            logger.info("✅ Webhook успешно удален")
        else:
            logger.error("❌ Не удалось удалить webhook")
        
        return
    
    # Установка webhook
    if args.url:
        webhook_url = args.url
        
        if set_webhook(token, webhook_url):
            logger.info(f"✅ Webhook успешно установлен: {webhook_url}")
        else:
            logger.error("❌ Не удалось установить webhook")
        
        return
    
    # Если не указаны аргументы
    parser.print_help()

if __name__ == "__main__":
    main()