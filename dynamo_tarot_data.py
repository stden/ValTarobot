"""
Модуль для работы с данными карт Таро в DynamoDB.
"""
import random
import logging
from typing import List, Dict, Any, Optional, Tuple, Union

# Импорт конфигурации
from config import AWS_REGION, ENVIRONMENT, TABLE_PREFIX, get_db_config

from dynamo_models import (
    CardModel, UserModel, ReadingModel, CardMap, 
    init_dynamodb
)

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def initialize_cards():
    """
    Инициализирует карты Таро в DynamoDB.
    """
    # Проверяем, существует ли таблица
    if not CardModel.exists():
        init_dynamodb()
        logger.info("Инициализированы таблицы DynamoDB")
    
    # Проверяем, есть ли карты в таблице
    cards_count = CardModel.count()
    if cards_count == 0:
        logger.warning("Карты Таро отсутствуют в базе данных!")
        return False
    
    logger.info(f"В базе данных {cards_count} карт Таро")
    return True

def get_card_by_id(card_id: int) -> Optional[Dict]:
    """
    Получает карту по ID.
    
    Args:
        card_id: ID карты
        
    Returns:
        dict: Словарь с данными карты или None, если карта не найдена
    """
    try:
        card = CardModel.get(card_id)
        return {
            'id': card.id,
            'name': card.name,
            'description': card.description,
            'upright_meaning': card.upright_meaning,
            'reversed_meaning': card.reversed_meaning,
            'image_url': card.image_url
        }
    except CardModel.DoesNotExist:
        logger.error(f"Карта с ID {card_id} не найдена")
        return None
    except Exception as e:
        logger.error(f"Ошибка при получении карты {card_id}: {e}")
        return None

def get_random_card() -> Tuple[Dict, bool]:
    """
    Получает случайную карту.
    
    Returns:
        tuple: (словарь с данными карты, флаг перевернутости)
    """
    try:
        # Используем фиксированное количество карт (78) вместо CardModel.count()
        cards_count = 78
        
        # Генерируем случайный ID
        random_id = random.randint(1, cards_count)
        card = get_card_by_id(random_id)
        
        if not card:
            logger.error(f"Не удалось получить карту с ID {random_id}")
            # Пробуем получить первую карту как запасной вариант
            card = get_card_by_id(1)
            if not card:
                logger.error("Нет доступных карт в базе данных")
                return None, False
        
        # Определяем, будет ли карта перевернутой (с вероятностью 30%)
        is_reversed = random.random() < 0.3
        
        return card, is_reversed
    except Exception as e:
        logger.error(f"Ошибка при получении случайной карты: {e}")
        return None, False

def get_daily_card(telegram_id: int) -> Optional[Dict]:
    """
    Получает ежедневную карту для пользователя.
    
    Args:
        telegram_id: Telegram ID пользователя
        
    Returns:
        dict: Словарь с данными о карте и чтении или None, если пользователь
              уже получал карту сегодня
    """
    try:
        # Получаем или создаем пользователя
        try:
            user = UserModel.get(telegram_id)
        except UserModel.DoesNotExist:
            # Создаем нового пользователя
            user = UserModel(telegram_id=telegram_id)
            user.save()
        
        # Проверяем, может ли пользователь получить ежедневную карту
        if not user.can_read_daily:
            logger.info(f"Пользователь {telegram_id} уже получал карту сегодня")
            return None
        
        # Получаем случайную карту
        card, is_reversed = get_random_card()
        if not card:
            return None
        
        # Создаем новое чтение
        cards_data = [{
            'card_id': card['id'],
            'name': card['name'],
            'position': 'daily',
            'is_reversed': is_reversed
        }]
        
        meaning = card['reversed_meaning'] if is_reversed else card['upright_meaning']
        interpretation = f"Карта дня: {card['name']}\n\n{meaning}"
        
        reading = ReadingModel.create_reading(
            telegram_id=telegram_id,
            layout_type='single',
            cards=cards_data,
            question="Ежедневное гадание",
            interpretation=interpretation
        )
        
        # Обновляем время последнего чтения для пользователя
        user.last_reading_date = reading.timestamp
        user.save()
        
        return {
            'card': card,
            'is_reversed': is_reversed,
            'reading_id': reading.id
        }
    except Exception as e:
        logger.error(f"Ошибка при получении ежедневной карты для пользователя {telegram_id}: {e}")
        return None

def get_user_reading_history(telegram_id: int, limit: int = 5) -> List[Dict]:
    """
    Получает историю чтений пользователя.
    
    Args:
        telegram_id: Telegram ID пользователя
        limit: Максимальное количество записей
        
    Returns:
        list: Список чтений
    """
    try:
        readings = list(ReadingModel.scan(
            filter_condition=(ReadingModel.telegram_id == telegram_id),
            limit=limit
        ))
        
        results = []
        for reading in readings:
            cards_info = []
            for card_map in reading.cards:
                card_info = f"{card_map.name}"
                if card_map.is_reversed:
                    card_info += " (⚡️ перевернута)"
                cards_info.append(card_info)
            
            results.append({
                'id': reading.id,
                'timestamp': reading.timestamp,
                'layout_type': reading.layout_type,
                'question': reading.question,
                'cards': cards_info,
                'interpretation': reading.interpretation
            })
        
        # Сортируем по времени, сначала новые
        results.sort(key=lambda x: x['timestamp'], reverse=True)
        return results
    except Exception as e:
        logger.error(f"Ошибка при получении истории чтений для пользователя {telegram_id}: {e}")
        return []

def register_user(telegram_id: int, username: str = None, first_name: str = None, last_name: str = None) -> bool:
    """
    Регистрирует пользователя в базе данных.
    
    Args:
        telegram_id: Telegram ID пользователя
        username: Имя пользователя
        first_name: Имя
        last_name: Фамилия
        
    Returns:
        bool: True, если регистрация успешна, иначе False
    """
    try:
        UserModel.get_or_create(
            telegram_id=telegram_id,
            username=username,
            first_name=first_name,
            last_name=last_name
        )
        return True
    except Exception as e:
        logger.error(f"Ошибка при регистрации пользователя {telegram_id}: {e}")
        return False