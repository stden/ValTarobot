#!/usr/bin/env python3
"""
Скрипт для инициализации данных в DynamoDB.
Создает необходимые таблицы и заполняет начальными данными.
"""
import os
import json
import logging
from datetime import datetime

from dynamo_models import (
    CardModel, UserModel, ReadingModel, BotTextModel, 
    init_dynamodb
)
import dynamo_bot_texts

# Настройка логирования
logging.basicConfig(level=logging.INFO, 
                    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def initialize_dynamodb():
    """
    Инициализирует DynamoDB для Tarot Bot.
    Создает необходимые таблицы и заполняет их начальными данными.
    """
    # Инициализируем таблицы
    if init_dynamodb():
        logger.info("Таблицы DynamoDB успешно инициализированы")
    else:
        logger.error("Ошибка при инициализации таблиц DynamoDB")
        return False
    
    # Заполняем таблицу с текстами бота
    if dynamo_bot_texts.populate_bot_texts():
        logger.info("Тексты бота успешно добавлены в базу данных")
    
    # Загружаем карты Таро из JSON-файла
    cards_file = "tarot_cards.json"
    if os.path.exists(cards_file):
        try:
            with open(cards_file, 'r', encoding='utf-8') as f:
                cards_data = json.load(f)
            
            # Заполняем таблицу с картами
            cards_count = 0
            for card in cards_data:
                try:
                    # Проверяем, существует ли карта
                    try:
                        CardModel.get(card['id'])
                        logger.debug(f"Карта {card['id']} уже существует")
                    except CardModel.DoesNotExist:
                        # Создаем карту
                        CardModel(
                            id=card['id'],
                            name=card['name'],
                            description=card['description'],
                            upright_meaning=card['upright_meaning'],
                            reversed_meaning=card['reversed_meaning'],
                            image_url=card.get('image_url')
                        ).save()
                        cards_count += 1
                except Exception as e:
                    logger.error(f"Ошибка при добавлении карты {card.get('id')}: {e}")
            
            if cards_count > 0:
                logger.info(f"Добавлено {cards_count} карт Таро")
            else:
                logger.info("Все карты Таро уже существуют в базе данных")
        except Exception as e:
            logger.error(f"Ошибка при загрузке карт из файла {cards_file}: {e}")
    else:
        logger.warning(f"Файл с картами {cards_file} не найден")
    
    # Проверяем количество данных
    cards_count = CardModel.count()
    users_count = UserModel.count()
    readings_count = ReadingModel.count()
    texts_count = BotTextModel.count()
    
    logger.info("\nСтатистика данных в DynamoDB:")
    logger.info(f"- Карт: {cards_count}")
    logger.info(f"- Пользователей: {users_count}")
    logger.info(f"- Чтений: {readings_count}")
    logger.info(f"- Текстов бота: {texts_count}")
    
    return True

def create_sample_data():
    """
    Создает тестовые данные для отладки.
    """
    # Создаем тестового пользователя
    test_user_id = 123456789
    try:
        user = UserModel.get_or_create(
            telegram_id=test_user_id,
            username="test_user",
            first_name="Test",
            last_name="User"
        )
        logger.info(f"Создан тестовый пользователь: {user.telegram_id}")
    except Exception as e:
        logger.error(f"Ошибка при создании тестового пользователя: {e}")
    
    # Создаем тестовое чтение
    try:
        # Получаем случайную карту
        card = CardModel.get(1)  # Берем первую карту
        
        cards_data = [{
            'card_id': card.id,
            'name': card.name,
            'position': 'test',
            'is_reversed': False
        }]
        
        reading = ReadingModel.create_reading(
            telegram_id=test_user_id,
            layout_type='single',
            cards=cards_data,
            question="Тестовый вопрос",
            interpretation="Тестовая интерпретация"
        )
        
        if reading:
            logger.info(f"Создано тестовое чтение: {reading.id}")
    except Exception as e:
        logger.error(f"Ошибка при создании тестового чтения: {e}")

if __name__ == "__main__":
    if initialize_dynamodb():
        logger.info("Инициализация DynamoDB успешно завершена!")
        
        # Раскомментируйте следующую строку для создания тестовых данных
        # create_sample_data()
    else:
        logger.error("Инициализация DynamoDB завершилась с ошибками.")