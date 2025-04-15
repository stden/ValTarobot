#!/usr/bin/env python3
"""
Скрипт для запуска бота Таро с использованием DynamoDB.
"""

import logging
import sys
from dynamo_models import init_dynamodb
from bot import run_bot

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler('tarot_bot.log')
    ]
)

logger = logging.getLogger(__name__)

if __name__ == "__main__":
    try:
        logger.info("Инициализация DynamoDB")
        init_dynamodb()
        
        logger.info("Запуск бота Таро")
        run_bot()
    except KeyboardInterrupt:
        logger.info("Бот остановлен пользователем")
    except Exception as e:
        logger.error(f"Ошибка при запуске бота: {e}", exc_info=True)