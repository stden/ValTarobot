#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Точка входа для AWS Elastic Beanstalk.
Запускает Flask-приложение и административный интерфейс.
"""

import os
import logging
from flask import Flask, request, jsonify, redirect, url_for
from dotenv import load_dotenv

# Загрузка переменных окружения
load_dotenv()

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('/var/log/tarot-bot/app.log')
    ]
)
logger = logging.getLogger(__name__)

# Импорт Flask-приложения
from main_web import app as admin_app

# Создание Flask-приложения
application = Flask(__name__)

# Настройка Flask
application.secret_key = os.environ.get("SESSION_SECRET", "tarot-bot-secret-key")

# Конфигурация для DynamoDB
application.config['AWS_REGION'] = os.environ.get('APP_REGION', 'eu-north-1')
application.config['USE_DYNAMODB'] = os.environ.get('USE_DYNAMODB', 'True').lower() == 'true'
application.config['DYNAMODB_ENDPOINT'] = os.environ.get('DYNAMODB_ENDPOINT', '')

# Проверка наличия токена Telegram
if not os.environ.get('TELEGRAM_BOT_TOKEN'):
    logger.error("TELEGRAM_BOT_TOKEN не установлен!")

# Проверка наличия API ключа OpenAI
if not os.environ.get('OPENAI_API_KEY'):
    logger.error("OPENAI_API_KEY не установлен!")

# Маршруты для проверки состояния
@application.route('/health')
def health():
    """Проверка работоспособности приложения."""
    return jsonify({'status': 'healthy'})

@application.route('/')
def index():
    """Перенаправление на административный интерфейс."""
    return redirect(url_for('admin_index'))

# Маршрут для административного интерфейса
@application.route('/admin')
def admin_index():
    """Административный интерфейс."""
    return admin_app.index(request)

# Обработка webhook от Telegram
@application.route('/webhook', methods=['POST'])
def webhook():
    """Обработка webhook от Telegram."""
    if request.method == 'POST':
        update = request.get_json()
        logger.info(f"Получено обновление: {update.get('update_id')}")
        
        # Здесь должна быть обработка обновления от Telegram
        # В реальном приложении это будет перенаправлено на бота
        
        return jsonify({'status': 'success'})
    
    return jsonify({'status': 'error', 'message': 'Only POST requests are allowed'})

if __name__ == '__main__':
    # Запуск приложения
    port = int(os.environ.get('PORT', 5000))
    application.run(host='0.0.0.0', port=port)