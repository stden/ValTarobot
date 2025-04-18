"""
Модуль для работы с данными карт Таро в DynamoDB.
"""
import json
import os
import random
import logging
import time
from datetime import datetime, timedelta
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
    try:
        # Получаем общее количество карт
        cards_count = sum(1 for _ in CardModel.scan())
        logger.info(f"В базе данных {cards_count} карт Таро")

        if cards_count == 0:
            logger.warning("Карты Таро отсутствуют в базе данных!")
            return False

        return True
    except Exception as e:
        logger.error(f"Ошибка при инициализации карт: {e}")
        # В случае ошибки возвращаем True, чтобы не блокировать работу бота
        return True

def get_all_cards() -> List[CardModel]:
    """
    Получает все карты из базы данных.

    Returns:
        List[CardModel]: Список всех карт Таро
    """
    try:
        # Получаем все карты из базы данных
        cards = list(CardModel.scan())

        # Сортируем карты по ID для стабильного порядка
        cards.sort(key=lambda card: card.id)

        logger.info(f"Получено {len(cards)} карт Таро из базы данных")
        return cards
    except Exception as e:
        logger.error(f"Ошибка при получении всех карт Таро: {e}")
        return []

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
    # Создаем словарь с данными карты "Шут" на случай, если не удастся получить карту из БД
    default_card = {
        'id': 1,
        'name': 'Шут',
        'description': 'Карта новых начинаний и свободного духа. Шут символизирует начало путешествия, спонтанность, свободу от условностей и веру в свои возможности.',
        'upright_meaning': 'Новые начинания, приключения, спонтанность, потенциал, свобода, дух авантюризма, невинность, неопытность, оптимизм, чистый ум.',
        'reversed_meaning': 'Безрассудство, необдуманные решения, наивность, риск, опрометчивость, отсутствие направления, потенциальная опасность.',
        'image_url': None
    }

    try:
        # Если у нас есть полный доступ к БД, пробуем получить все карты
        all_cards = []
        try:
            # Пробуем загрузить все карты
            for card in CardModel.scan(limit=100):
                all_cards.append({
                    'id': card.id,
                    'name': card.name,
                    'description': card.description,
                    'upright_meaning': card.upright_meaning,
                    'reversed_meaning': card.reversed_meaning,
                    'image_url': card.image_url
                })

            if all_cards:
                # Если карты успешно загружены, выбираем случайную
                card = random.choice(all_cards)
                is_reversed = random.random() < 0.3
                logger.info(f"Выбрана случайная карта: {card['name']} (из {len(all_cards)} доступных карт)")

                # Проверяем, есть ли у карты изображение, и генерируем его при необходимости
                card = ensure_card_has_image(card, is_reversed)

                return card, is_reversed
            else:
                logger.warning("Scan вернул пустой список карт")
        except Exception as scan_error:
            logger.error(f"Ошибка при сканировании карт: {scan_error}")

        # Если сканирование не удалось или не вернуло карт, используем предопределенный список
        # Предопределенные ID основных карт Старших Арканов
        major_arcana_ids = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22]

        # Пробуем получить случайную карту из Старших Арканов
        for _ in range(3):
            random_id = random.choice(major_arcana_ids)
            card = get_card_by_id(random_id)

            if card:
                is_reversed = random.random() < 0.3
                logger.info(f"Выбрана карта из Старших Арканов: {card['name']} (ID: {random_id})")

                # Проверяем, есть ли у карты изображение, и генерируем его при необходимости
                card = ensure_card_has_image(card, is_reversed)

                return card, is_reversed

        # Если не удалось получить из Старших Арканов, пробуем любой ID
        for attempt in range(5):
            # Используем полный диапазон (78 карт)
            random_id = random.randint(1, 78)
            card = get_card_by_id(random_id)

            if card:
                is_reversed = random.random() < 0.3
                logger.info(f"Выбрана карта по ID: {card['name']} (ID: {random_id}, попытка: {attempt+1})")

                # Проверяем, есть ли у карты изображение, и генерируем его при необходимости
                card = ensure_card_has_image(card, is_reversed)

                return card, is_reversed

            # Делаем паузу между попытками
            if attempt < 4:  # Не делаем паузу на последней попытке
                time.sleep(0.1)

        # Если все попытки не удались, запускаем скрипт для загрузки карт, если он существует
        try:
            if os.path.exists("fix_tarot_cards.py"):
                logger.warning("Пытаемся автоматически исправить проблему с картами...")
                import importlib.util
                spec = importlib.util.spec_from_file_location("fix_tarot_cards", "fix_tarot_cards.py")
                if spec:
                    fix_tarot_cards = importlib.util.module_from_spec(spec)
                    spec.loader.exec_module(fix_tarot_cards)
                    fix_tarot_cards.fix_cards()
                    logger.info("Исправление карт запущено")

                    # Пробуем еще раз получить карту после исправления
                    for attempt in range(2):
                        random_id = random.randint(1, 78)
                        card = get_card_by_id(random_id)

                        if card:
                            is_reversed = random.random() < 0.3
                            logger.info(f"Получена карта после исправления: {card['name']}")

                            # Проверяем, есть ли у карты изображение, и генерируем его при необходимости
                            card = ensure_card_has_image(card, is_reversed)

                            return card, is_reversed
        except Exception as fix_error:
            logger.error(f"Ошибка при автоматическом исправлении карт: {fix_error}")

        # Если все предыдущие методы не сработали, используем карту по умолчанию
        logger.warning("Используем карту по умолчанию (Шут)")
        is_reversed = random.random() < 0.3

        # Даже для карты по умолчанию пытаемся сгенерировать изображение
        default_card = ensure_card_has_image(default_card, is_reversed)

        return default_card, is_reversed

    except Exception as e:
        logger.error(f"Критическая ошибка при получении случайной карты: {e}")
        # Всегда возвращаем карту по умолчанию в случае ошибки
        is_reversed = random.random() < 0.3

        # Даже для карты по умолчанию пытаемся сгенерировать изображение
        default_card = ensure_card_has_image(default_card, is_reversed)

        return default_card, is_reversed

def ensure_card_has_image(card: Dict, is_reversed: bool) -> Dict:
    """
    Проверяет, есть ли у карты изображение, и генерирует его при необходимости.

    Args:
        card: Словарь с данными карты
        is_reversed: Флаг перевернутости карты

    Returns:
        Dict: Обновленный словарь с данными карты
    """
    # Если у карты нет изображения, пытаемся его сгенерировать
    if not card['image_url']:
        logger.info(f"У карты {card['name']} отсутствует изображение, пытаемся сгенерировать")
        try:
            # Импортируем функцию для генерации изображения
            from s3_utils import generate_card_image

            # Генерируем изображение
            image_url = generate_card_image(card['name'], is_reversed)

            if image_url:
                logger.info(f"Сгенерировано изображение для карты {card['name']}: {image_url}")

                # Обновляем URL изображения в карте
                card['image_url'] = image_url

                # Если это карта из базы данных, обновляем её
                try:
                    card_model = CardModel.get(card['id'])
                    card_model.image_url = image_url
                    card_model.save()
                    logger.info(f"Обновлена запись в БД для карты {card['name']} с новым URL изображения")
                except Exception as db_error:
                    logger.error(f"Ошибка при обновлении записи в БД для карты {card['name']}: {db_error}")
            else:
                logger.warning(f"Не удалось сгенерировать изображение для карты {card['name']}")
        except Exception as e:
            logger.error(f"Ошибка при генерации изображения для карты {card['name']}: {e}")

    # Проверяем, работает ли существующее изображение
    elif card['image_url']:
        try:
            import requests

            # Проверяем доступность изображения с таймаутом
            response = requests.head(card['image_url'], timeout=5)

            # Если изображение недоступно, пытаемся сгенерировать новое
            if response.status_code != 200:
                logger.warning(f"Изображение для карты {card['name']} недоступно (статус {response.status_code}), генерируем новое")

                # Импортируем функцию для генерации изображения
                from s3_utils import generate_card_image

                # Генерируем изображение
                image_url = generate_card_image(card['name'], is_reversed)

                if image_url:
                    logger.info(f"Сгенерировано новое изображение для карты {card['name']}: {image_url}")

                    # Обновляем URL изображения в карте
                    card['image_url'] = image_url

                    # Если это карта из базы данных, обновляем её
                    try:
                        card_model = CardModel.get(card['id'])
                        card_model.image_url = image_url
                        card_model.save()
                        logger.info(f"Обновлена запись в БД для карты {card['name']} с новым URL изображения")
                    except Exception as db_error:
                        logger.error(f"Ошибка при обновлении записи в БД для карты {card['name']}: {db_error}")
        except Exception as e:
            logger.error(f"Ошибка при проверке доступности изображения для карты {card['name']}: {e}")

    return card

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

        # Карта уже должна иметь изображение, так как get_random_card вызывает ensure_card_has_image,
        # но на всякий случай проверяем еще раз
        card = ensure_card_has_image(card, is_reversed)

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
