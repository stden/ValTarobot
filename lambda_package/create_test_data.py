#!/usr/bin/env python3
"""
Скрипт для создания тестовых данных в DynamoDB.
"""
import os
import logging
from datetime import datetime

from dynamo_models import (
    CardModel, UserModel, ReadingModel, BotTextModel, CardMap
)

# Настройка логирования
logging.basicConfig(level=logging.INFO, 
                    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def create_test_cards():
    """Создает тестовые карты Таро."""
    try:
        cards = [
            {
                'id': 1,
                'name': 'Шут',
                'description': 'Карта Шут символизирует начало нового пути, неопытность и спонтанность.',
                'upright_meaning': 'Новые начинания, спонтанность, свобода, невинность, приключения, идеализм.',
                'reversed_meaning': 'Безрассудство, необдуманные поступки, риск, наивность, апатия.'
            },
            {
                'id': 2,
                'name': 'Маг',
                'description': 'Карта Маг символизирует силу воли, творчество и способность манипулировать элементами.',
                'upright_meaning': 'Сила воли, творчество, мастерство, уверенность, самовыражение.',
                'reversed_meaning': 'Обман, неуверенность, злоупотребление силой, нерешительность.'
            },
            {
                'id': 3,
                'name': 'Верховная Жрица',
                'description': 'Карта Верховная Жрица символизирует тайну, интуицию и внутреннюю мудрость.',
                'upright_meaning': 'Интуиция, подсознание, тайна, мудрость, скрытые знания.',
                'reversed_meaning': 'Тайны, неприступность, подавленные чувства, отказ от интуиции.'
            }
        ]
        
        count = 0
        for card_data in cards:
            try:
                card = CardModel(
                    id=card_data['id'],
                    name=card_data['name'],
                    description=card_data['description'],
                    upright_meaning=card_data['upright_meaning'],
                    reversed_meaning=card_data['reversed_meaning'],
                    image_url=None
                )
                card.save()
                count += 1
                logger.info(f"Создана карта: {card.name}")
            except Exception as e:
                logger.error(f"Ошибка при создании карты {card_data['name']}: {e}")
        
        logger.info(f"Создано тестовых карт: {count}")
        return count
    except Exception as e:
        logger.error(f"Ошибка при создании тестовых карт: {e}")
        return 0

def create_test_user():
    """Создает тестового пользователя."""
    try:
        user = UserModel(
            telegram_id=123456789,
            username="test_user",
            first_name="Иван",
            last_name="Тестовый"
        )
        user.save()
        logger.info(f"Создан тестовый пользователь: {user.first_name} {user.last_name}")
        return user
    except Exception as e:
        logger.error(f"Ошибка при создании тестового пользователя: {e}")
        return None

def create_test_reading(user, card):
    """Создает тестовое чтение для пользователя."""
    try:
        # Создаем карты для чтения
        cards_data = [
            CardMap(
                card_id=card.id,
                name=card.name,
                position="Текущая ситуация",
                is_reversed=False
            )
        ]
        
        # Создаем чтение
        reading = ReadingModel(
            id="test-reading-1",
            telegram_id=user.telegram_id,
            layout_type="single",
            question="Что меня ждет сегодня?",
            cards=cards_data,
            interpretation=f"Сегодня вас ждет день, наполненный энергией {card.name}. {card.upright_meaning}"
        )
        reading.save()
        
        logger.info(f"Создано тестовое чтение: {reading.id}")
        return reading
    except Exception as e:
        logger.error(f"Ошибка при создании тестового чтения: {e}")
        return None

def create_test_bot_texts():
    """Создает тестовые тексты бота."""
    try:
        texts = [
            {
                'key': 'start_greeting',
                'text': 'Привет! Я бот для гадания на Таро. Нажми /help для получения справки.',
                'description': 'Приветственное сообщение при команде /start'
            },
            {
                'key': 'help_message',
                'text': 'Доступные команды:\n/start - Начать работу с ботом\n/help - Показать эту справку\n/daily - Получить ежедневное гадание\n/history - Просмотреть историю гаданий',
                'description': 'Сообщение помощи при команде /help'
            },
            {
                'key': 'daily_intro',
                'text': 'Ваша карта дня:',
                'description': 'Вступление перед показом ежедневной карты'
            }
        ]
        
        count = 0
        for text_data in texts:
            try:
                text = BotTextModel(
                    key=text_data['key'],
                    text=text_data['text'],
                    description=text_data['description']
                )
                text.save()
                count += 1
                logger.info(f"Создан текст бота: {text.key}")
            except Exception as e:
                logger.error(f"Ошибка при создании текста бота {text_data['key']}: {e}")
        
        logger.info(f"Создано тестовых текстов бота: {count}")
        return count
    except Exception as e:
        logger.error(f"Ошибка при создании тестовых текстов бота: {e}")
        return 0

def main():
    """Основная функция для создания тестовых данных."""
    logger.info("Начинаю создание тестовых данных в DynamoDB...")
    
    # Создаем тестовые карты
    cards_count = create_test_cards()
    
    # Создаем тестового пользователя
    user = create_test_user()
    
    # Создаем тестовое чтение, если есть пользователь и карты
    if user and cards_count > 0:
        # Получаем первую карту для чтения
        try:
            card = CardModel.get(1)
            if card:
                create_test_reading(user, card)
        except Exception as e:
            logger.error(f"Ошибка при получении карты для чтения: {e}")
    
    # Создаем тестовые тексты бота
    create_test_bot_texts()
    
    logger.info("Создание тестовых данных завершено!")

if __name__ == "__main__":
    main()