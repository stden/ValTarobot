#!/usr/bin/env python3
"""
Скрипт для инициализации и заполнения таблиц DynamoDB с использованием PynamoDB.
"""
import os
import json
import logging
import uuid
from datetime import datetime

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
)
logger = logging.getLogger(__name__)

# Импортируем необходимые модули
try:
    from dynamo_models import TarotCardModel, BotTextModel, ButtonModel, UserModel, ReadingModel, PaymentModel, OpenAIPromptModel
    logger.info("Успешно импортированы модели из dynamo_models")
except ImportError:
    logger.error("Ошибка при импорте моделей из dynamo_models")
    exit(1)

def load_tarot_cards():
    """
    Загружает карты Таро в таблицу TarotCards.
    
    Returns:
        int: Количество загруженных карт
    """
    # Проверяем, есть ли уже карты в таблице
    try:
        if TarotCardModel.exists():
            count = sum(1 for _ in TarotCardModel.scan())
            if count > 0:
                logger.info(f"В таблице TarotCards уже есть {count} карт")
                return count
        else:
            logger.info("Таблица TarotCards не существует, создаем...")
            TarotCardModel.create_table(read_capacity_units=1, write_capacity_units=1, wait=True)
    except Exception as e:
        logger.error(f"Ошибка при проверке таблицы TarotCards: {e}")
        return 0
    
    # Создаем стандартную колоду Таро
    cards = []
    
    # Старшие арканы (22 карты)
    major_arcana = [
        {"card_id": "major-0", "name": "Шут", "name_en": "The Fool", "arcana": "major", "suit": None, "value": 0, "description": "Начало пути, спонтанность, невинность, потенциал"},
        {"card_id": "major-1", "name": "Маг", "name_en": "The Magician", "arcana": "major", "suit": None, "value": 1, "description": "Мастерство, манипуляция энергиями, сознательное творчество"},
        {"card_id": "major-2", "name": "Верховная Жрица", "name_en": "The High Priestess", "arcana": "major", "suit": None, "value": 2, "description": "Интуиция, подсознание, тайные знания, внутренняя мудрость"},
        {"card_id": "major-3", "name": "Императрица", "name_en": "The Empress", "arcana": "major", "suit": None, "value": 3, "description": "Плодородие, материнство, изобилие, творческая энергия"},
        {"card_id": "major-4", "name": "Император", "name_en": "The Emperor", "arcana": "major", "suit": None, "value": 4, "description": "Власть, структура, контроль, отцовская фигура"},
        {"card_id": "major-5", "name": "Иерофант", "name_en": "The Hierophant", "arcana": "major", "suit": None, "value": 5, "description": "Традиция, социальный порядок, конформизм, образование"},
    ]
    
    # Загружаем карты в таблицу
    count = 0
    for card_data in major_arcana:
        try:
            # Добавляем URL для изображений и другие необходимые поля
            card_data["image_url"] = f"https://example.com/tarot/images/{card_data['card_id']}.jpg"
            card_data["img_reverse_url"] = f"https://example.com/tarot/images/{card_data['card_id']}_reversed.jpg"
            card_data["keywords"] = card_data["description"].split(", ")
            card_data["description_long"] = f"Подробное описание карты {card_data['name']}. {card_data['description']}"
            card_data["description_reversed"] = f"Значение {card_data['name']} в перевернутом положении: противоположность основного значения"
            card_data["created_at"] = datetime.now().isoformat()
            card_data["updated_at"] = datetime.now().isoformat()
            
            # Создаем модель карты и сохраняем
            card = TarotCardModel(
                card_id=card_data["card_id"],
                name=card_data["name"],
                name_en=card_data["name_en"],
                arcana=card_data["arcana"],
                suit=card_data["suit"],
                value=card_data["value"],
                description=card_data["description"],
                description_long=card_data["description_long"],
                description_reversed=card_data["description_reversed"],
                image_url=card_data["image_url"],
                img_reverse_url=card_data["img_reverse_url"],
                keywords=card_data["keywords"],
                created_at=card_data["created_at"],
                updated_at=card_data["updated_at"]
            )
            card.save()
            count += 1
            logger.info(f"Загружена карта: {card_data['name']}")
        except Exception as e:
            logger.error(f"Ошибка при загрузке карты {card_data['name']}: {e}")
    
    logger.info(f"Загружено {count} карт Таро в таблицу TarotCards")
    return count

def load_bot_texts():
    """
    Загружает тексты бота в таблицу BotTexts.
    
    Returns:
        int: Количество загруженных текстов
    """
    # Проверяем, есть ли уже тексты в таблице
    try:
        if BotTextModel.exists():
            count = sum(1 for _ in BotTextModel.scan())
            if count > 0:
                logger.info(f"В таблице BotTexts уже есть {count} текстов")
                return count
        else:
            logger.info("Таблица BotTexts не существует, создаем...")
            BotTextModel.create_table(read_capacity_units=1, write_capacity_units=1, wait=True)
    except Exception as e:
        logger.error(f"Ошибка при проверке таблицы BotTexts: {e}")
        return 0
    
    # Основные тексты для бота
    texts = [
        {"key": "start_message", "text": "Привет! 👋 Я Валерия, ваш персональный таролог. Готова помочь вам разобраться в жизненных ситуациях с помощью карт Таро! Выберите интересующий вас расклад или напишите свой вопрос."},
        {"key": "help_text", "text": "🔮 <b>Как пользоваться ботом:</b>\n\n• Напишите свой вопрос или используйте команды\n• Выберите подходящий расклад\n• Получите трактовку карт с рекомендациями\n\n<b>Доступные команды:</b>\n/start - Начать работу с ботом\n/help - Показать эту справку\n/daily - Карта дня\n/history - История раскладов\n/complex - Комплексный расклад\n/advanced - Продвинутые расклады\n\n<b>Примеры вопросов:</b>\n• Что меня ждет в отношениях?\n• Как мне добиться повышения на работе?\n• Стоит ли менять место жительства?"},
    ]
    
    # Загружаем тексты в таблицу
    count = 0
    for text_data in texts:
        try:
            text = BotTextModel(
                key=text_data["key"],
                text=text_data["text"],
                created_at=datetime.now().isoformat(),
                updated_at=datetime.now().isoformat()
            )
            text.save()
            count += 1
            logger.info(f"Загружен текст: {text_data['key']}")
        except Exception as e:
            logger.error(f"Ошибка при загрузке текста {text_data['key']}: {e}")
    
    logger.info(f"Загружено {count} текстов бота в таблицу BotTexts")
    return count

def load_buttons():
    """
    Загружает тексты кнопок в таблицу Buttons.
    
    Returns:
        int: Количество загруженных кнопок
    """
    # Проверяем, есть ли уже кнопки в таблице
    try:
        if ButtonModel.exists():
            count = sum(1 for _ in ButtonModel.scan())
            if count > 0:
                logger.info(f"В таблице Buttons уже есть {count} кнопок")
                return count
        else:
            logger.info("Таблица Buttons не существует, создаем...")
            ButtonModel.create_table(read_capacity_units=1, write_capacity_units=1, wait=True)
    except Exception as e:
        logger.error(f"Ошибка при проверке таблицы Buttons: {e}")
        return 0
    
    # Основные кнопки для бота
    buttons = [
        {"key": "daily_card", "text": "🎴 Карта дня", "is_visible": True},
        {"key": "three_card", "text": "🔮 Расклад на три карты", "is_visible": True},
        {"key": "celtic_cross", "text": "✝️ Кельтский крест", "is_visible": True},
        {"key": "complex_reading", "text": "📊 Комплексный расклад", "is_visible": True},
        {"key": "history", "text": "📚 История раскладов", "is_visible": True},
        {"key": "help", "text": "❓ Помощь", "is_visible": True},
    ]
    
    # Загружаем кнопки в таблицу
    count = 0
    for button_data in buttons:
        try:
            button = ButtonModel(
                key=button_data["key"],
                text=button_data["text"],
                is_visible=button_data["is_visible"],
                created_at=datetime.now().isoformat(),
                updated_at=datetime.now().isoformat()
            )
            button.save()
            count += 1
            logger.info(f"Загружена кнопка: {button_data['key']}")
        except Exception as e:
            logger.error(f"Ошибка при загрузке кнопки {button_data['key']}: {e}")
    
    logger.info(f"Загружено {count} кнопок в таблицу Buttons")
    return count

def main():
    """Основная функция скрипта."""
    logger.info("Начало инициализации таблиц DynamoDB")
    
    try:
        # Загружаем данные
        cards_count = load_tarot_cards()
        texts_count = load_bot_texts()
        buttons_count = load_buttons()
        
        # Выводим статистику
        logger.info("Инициализация таблиц DynamoDB завершена")
        logger.info(f"Загружено карт Таро: {cards_count}")
        logger.info(f"Загружено текстов бота: {texts_count}")
        logger.info(f"Загружено кнопок: {buttons_count}")
    except Exception as e:
        logger.error(f"Ошибка при инициализации таблиц DynamoDB: {e}", exc_info=True)

if __name__ == '__main__':
    main()