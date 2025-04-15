#!/usr/bin/env python3
"""
Скрипт для проверки успешности миграции данных в DynamoDB.
"""
import logging
import boto3
from botocore.exceptions import ClientError
import os

# Больше не нужно устанавливать переменную среды для префикса таблиц
# Используем единый префикс для всех таблиц

from dynamo_models import (
    CardModel, UserModel, ReadingModel, BotTextModel
)

# Настройка логирования
logging.basicConfig(level=logging.INFO, 
                    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def check_dynamodb_data():
    """Проверяет наличие данных в таблицах DynamoDB после миграции."""
    try:
        # Проверяем количество записей в каждой таблице
        cards_count = CardModel.count()
        users_count = UserModel.count()
        readings_count = ReadingModel.count()
        texts_count = BotTextModel.count()
        
        logger.info(f"Карт Таро в DynamoDB: {cards_count}")
        if cards_count > 0:
            # Выводим первые несколько карт для проверки
            for i, card in enumerate(CardModel.scan(limit=3)):
                logger.info(f"Карта {i+1}: {card.name}")
        
        logger.info(f"Пользователей в DynamoDB: {users_count}")
        if users_count > 0:
            # Выводим первых нескольких пользователей для проверки
            for i, user in enumerate(UserModel.scan(limit=3)):
                logger.info(f"Пользователь {i+1}: ID {user.telegram_id}, имя: {user.first_name}")
        
        logger.info(f"Чтений в DynamoDB: {readings_count}")
        if readings_count > 0:
            # Выводим первые несколько чтений для проверки
            for i, reading in enumerate(ReadingModel.scan(limit=3)):
                logger.info(f"Чтение {i+1}: ID {reading.id}, тип: {reading.layout_type}, карт: {len(reading.cards)}")
        
        logger.info(f"Текстов бота в DynamoDB: {texts_count}")
        if texts_count > 0:
            # Выводим первые несколько текстов для проверки
            for i, text in enumerate(BotTextModel.scan(limit=3)):
                logger.info(f"Текст {i+1}: Ключ '{text.key}', текст: '{text.text[:50]}...'")
        
        return True
    except ClientError as e:
        logger.error(f"Ошибка при проверке данных в DynamoDB: {e}")
        return False
    except Exception as e:
        logger.error(f"Неизвестная ошибка: {e}")
        return False

def main():
    """Основная функция для проверки данных в DynamoDB."""
    logger.info("Начинаю проверку данных в DynamoDB...")
    
    # Проверяем данные
    if check_dynamodb_data():
        logger.info("Данные в DynamoDB успешно проверены")
        return True
    else:
        logger.error("Ошибка при проверке данных в DynamoDB")
        return False

if __name__ == "__main__":
    main()