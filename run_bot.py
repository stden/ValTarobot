#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Скрипт запуска Telegram бота для AWS Elastic Beanstalk.
Запускает бота в режиме polling без веб-интерфейса.
"""

import os
import sys
import logging
import threading
from dotenv import load_dotenv

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('/var/log/tarot-bot/bot.log')
    ]
)
logger = logging.getLogger(__name__)

# Загрузка переменных окружения
load_dotenv()

def main():
    """Основная функция запуска бота."""
    # Импорт здесь, чтобы убедиться, что логирование и переменные окружения уже настроены
    from bot import run_bot
    
    # Проверка наличия токена
    if not os.environ.get('TELEGRAM_BOT_TOKEN'):
        logger.error("TELEGRAM_BOT_TOKEN не установлен!")
        sys.exit(1)
    
    # Запуск бота с игнорированием блокировки (force=True)
    logger.info("Запуск Telegram-бота...")
    run_bot(force=True)

if __name__ == '__main__':
    try:
        main()
    except Exception as e:
        logger.error(f"Ошибка при запуске бота: {e}")
        sys.exit(1)