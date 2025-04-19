#!/usr/bin/env python3
"""
Централизованная точка входа для всех компонентов Tarot Bot.
Может запускать бота, веб-интерфейс или оба компонента вместе.
"""

import os
import sys
import threading
import logging
import argparse
import uvicorn
from dotenv import load_dotenv

# Загружаем переменные окружения
load_dotenv()

# Настройка логирования
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Импортируем менеджер базы данных
from db import DynamoDBManager


def init_database():
    """Централизованная инициализация базы данных."""
    try:
        logger.info("Начинаем инициализацию базы данных...")
        
        # Инициализируем DynamoDB
        DynamoDBManager.init_db()
        
        # Создаем таблицы, если они не существуют
        tables_created = DynamoDBManager.create_tables()
        logger.info(f"Создано таблиц: {tables_created}")
        
        # Загружаем начальные данные, если были созданы новые таблицы
        if tables_created > 0:
            logger.info("Загружаем начальные данные...")
            DynamoDBManager.populate_default_data()
        
        logger.info("База данных успешно инициализирована")
        return True
    except Exception as e:
        logger.error(f"Ошибка при инициализации базы данных: {e}")
        return False


def start_bot():
    """Запускает Telegram бота."""
    from bot import run_bot
    logger.info("Запускаем Telegram бота...")
    run_bot(force=True)


def start_admin():
    """Запускает административный веб-интерфейс."""
    from fastapi_app import app
    logger.info("Запускаем административный веб-интерфейс...")
    uvicorn.run(app, host="0.0.0.0", port=int(os.getenv("FASTAPI_PORT", 8000)))


def start_all():
    """Запускает все компоненты в отдельных потоках."""
    # Бот в отдельном потоке
    bot_thread = threading.Thread(target=start_bot)
    bot_thread.daemon = True
    bot_thread.start()
    
    # Административный интерфейс в основном потоке
    start_admin()


def main():
    parser = argparse.ArgumentParser(description="Tarot Bot Starter")
    parser.add_argument("component", choices=["bot", "admin", "all"], 
                       help="Какой компонент запустить: bot (Telegram бот), admin (веб-интерфейс), all (всё вместе)")
    parser.add_argument("--skip-db-init", action="store_true", 
                       help="Пропустить инициализацию базы данных")
    
    args = parser.parse_args()
    
    # Инициализация базы данных (если не пропущена)
    if not args.skip_db_init:
        if not init_database():
            logger.error("Не удалось инициализировать базу данных. Продолжаем с ограниченной функциональностью.")
    
    # Запуск компонентов
    if args.component == "bot":
        start_bot()
    elif args.component == "admin":
        start_admin()
    elif args.component == "all":
        start_all()
    else:
        logger.error(f"Неизвестный компонент: {args.component}")
        sys.exit(1)


if __name__ == "__main__":
    main()
