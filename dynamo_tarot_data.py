"""
Модуль для работы с данными карт Таро в DynamoDB.
"""
import os
import random
import time
from typing import List, Dict, Optional, Tuple

from logging_config import logger

from dynamo_models import (
    CardModel, UserModel, ReadingModel, init_dynamodb
)


# Импорт конфигурации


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

        # Сортируем карты по ключу для стабильного порядка
        cards.sort(key=lambda card: card.key)

        logger.info(f"Получено {len(cards)} карт Таро из базы данных")
        return cards
    except Exception as e:
        logger.error(f"Ошибка при получении всех карт Таро: {e}")
        return []


def get_card_by_key(card_key: str) -> Optional[Dict]:
    """
    Получает карту по ключу.

    Args:
        card_key: Ключ карты

    Returns:
        dict: Словарь с данными карты или None, если карта не найдена
    """
    try:
        card = CardModel.get(card_key)
        return {
            'key': card.key,
            'id': int(card.key) if card.key.isdigit() else card.key,  # Add id field for backward compatibility
            'name': card.name,
            'description': card.description,
            'upright_meaning': card.upright_meaning,
            'reversed_meaning': card.reversed_meaning,
            'image_url': card.image_url
        }
    except CardModel.DoesNotExist:
        logger.error(f"Карта с ключом {card_key} не найдена")
        return None
    except Exception as e:
        logger.error(f"Ошибка при получении карты {card_key}: {e}")
        return None

def get_card_by_id(card_id: int) -> Optional[Dict]:
    """
    Получает карту по ID (устаревший метод, используйте get_card_by_key).

    Args:
        card_id: ID карты

    Returns:
        dict: Словарь с данными карты или None, если карта не найдена
    """
    try:
        card = CardModel.get_card_by_id(card_id)
        if card:
            return {
                'key': card.key,
                'id': int(card.key) if card.key.isdigit() else card.key,  # Add id field for backward compatibility
                'name': card.name,
                'description': card.description,
                'upright_meaning': card.upright_meaning,
                'reversed_meaning': card.reversed_meaning,
                'image_url': card.image_url
            }
        return None
    except Exception as e:
        logger.error(f"Ошибка при получении карты {card_id}: {e}")
        return None


def get_default_card() -> Dict:
    """
    Возвращает карту по умолчанию (Шут).

    Returns:
        Dict: Словарь с данными карты "Шут"
    """
    return {
        'key': '1',
        'id': 1,  # Add id field for backward compatibility
        'name': 'Шут',
        'description': 'Карта новых начинаний и свободного духа. Шут символизирует начало путешествия, спонтанность, свободу от условностей и веру в свои возможности.',
        'upright_meaning': 'Новые начинания, приключения, спонтанность, потенциал, свобода, дух авантюризма, невинность, неопытность, оптимизм, чистый ум.',
        'reversed_meaning': 'Безрассудство, необдуманные решения, наивность, риск, опрометчивость, отсутствие направления, потенциальная опасность.',
        'image_url': None
    }


def get_random_card_from_scan() -> Optional[Tuple[Dict, bool]]:
    """
    Пытается получить случайную карту из базы данных через сканирование.

    Returns:
        Optional[Tuple[Dict, bool]]: Кортеж (карта, флаг перевернутости) или None при ошибке
    """
    try:
        all_cards = []
        for card in CardModel.scan(limit=100):
            all_cards.append({
                'key': card.key,
                'id': int(card.key) if card.key.isdigit() else card.key,  # Add id field for backward compatibility
                'name': card.name,
                'description': card.description,
                'upright_meaning': card.upright_meaning,
                'reversed_meaning': card.reversed_meaning,
                'image_url': card.image_url
            })

        if not all_cards:
            logger.warning("Scan вернул пустой список карт")
            return None

        card = random.choice(all_cards)
        is_reversed = random.random() < 0.3
        logger.info(f"Выбрана случайная карта: {card['name']} (из {len(all_cards)} доступных карт)")

        return card, is_reversed
    except Exception as scan_error:
        logger.error(f"Ошибка при сканировании карт: {scan_error}")
        return None


def get_random_card_by_key(card_keys: List[str], max_attempts: int = 3, 
                         log_prefix: str = "") -> Optional[Tuple[Dict, bool]]:
    """
    Пытается получить случайную карту по ключу из списка.

    Args:
        card_keys: Список ключей карт для выбора
        max_attempts: Максимальное количество попыток
        log_prefix: Префикс для сообщений логирования

    Returns:
        Optional[Tuple[Dict, bool]]: Кортеж (карта, флаг перевернутости) или None при ошибке
    """
    for attempt in range(max_attempts):
        random_key = random.choice(card_keys)
        card = get_card_by_key(random_key)

        if card:
            is_reversed = random.random() < 0.3
            logger.info(f"{log_prefix}Выбрана карта: {card['name']} (Ключ: {random_key}, попытка: {attempt + 1})")
            return card, is_reversed

        # Делаем паузу между попытками, кроме последней
        if attempt < max_attempts - 1:
            time.sleep(0.1)

    return None

def get_random_card_by_id(card_ids: List[int], max_attempts: int = 3, 
                         log_prefix: str = "") -> Optional[Tuple[Dict, bool]]:
    """
    Пытается получить случайную карту по ID из списка (устаревший метод, используйте get_random_card_by_key).

    Args:
        card_ids: Список ID карт для выбора
        max_attempts: Максимальное количество попыток
        log_prefix: Префикс для сообщений логирования

    Returns:
        Optional[Tuple[Dict, bool]]: Кортеж (карта, флаг перевернутости) или None при ошибке
    """
    # Преобразуем ID в строки для использования в качестве ключей
    card_keys = [str(card_id) for card_id in card_ids]
    return get_random_card_by_key(card_keys, max_attempts, log_prefix)


def try_fix_cards() -> Optional[Tuple[Dict, bool]]:
    """
    Пытается исправить проблему с картами и получить случайную карту.

    Returns:
        Optional[Tuple[Dict, bool]]: Кортеж (карта, флаг перевернутости) или None при ошибке
    """
    try:
        if not os.path.exists("scripts/fix_tarot_cards.py"):
            return None

        logger.warning("Пытаемся автоматически исправить проблему с картами...")
        import importlib.util
        spec = importlib.util.spec_from_file_location("fix_tarot_cards", "scripts/fix_tarot_cards.py")
        if not spec:
            return None

        fix_tarot_cards = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(fix_tarot_cards)
        fix_tarot_cards.fix_cards()
        logger.info("Исправление карт запущено")

        # Пробуем получить карту после исправления
        # Преобразуем числовые ID в строковые ключи
        card_keys = [str(i) for i in range(1, 79)]
        return get_random_card_by_key(
            card_keys, 
            max_attempts=2,
            log_prefix="После исправления: "
        )
    except Exception as fix_error:
        logger.error(f"Ошибка при автоматическом исправлении карт: {fix_error}")
        return None


def get_random_card() -> Tuple[Dict, bool]:
    """
    Получает случайную карту.

    Returns:
        tuple: (словарь с данными карты, флаг перевернутости)
    """
    try:
        # Стратегия 1: Получить все карты через scan и выбрать случайную
        result = get_random_card_from_scan()
        if result:
            card, is_reversed = result
            card = ensure_card_has_image(card, is_reversed)
            return card, is_reversed

        # Стратегия 2: Выбрать случайную карту из Старших Арканов
        # Преобразуем числовые ID в строковые ключи
        major_arcana_keys = [str(i) for i in range(1, 23)]  # Ключи от "1" до "22"
        result = get_random_card_by_key(
            major_arcana_keys, 
            max_attempts=3,
            log_prefix="Старшие Арканы: "
        )
        if result:
            card, is_reversed = result
            card = ensure_card_has_image(card, is_reversed)
            return card, is_reversed

        # Стратегия 3: Выбрать случайную карту из всей колоды
        # Преобразуем числовые ID в строковые ключи
        all_card_keys = [str(i) for i in range(1, 79)]  # Ключи от "1" до "78"
        result = get_random_card_by_key(
            all_card_keys,
            max_attempts=5,
            log_prefix="Вся колода: "
        )
        if result:
            card, is_reversed = result
            card = ensure_card_has_image(card, is_reversed)
            return card, is_reversed

        # Стратегия 4: Попытаться исправить проблему с картами
        result = try_fix_cards()
        if result:
            card, is_reversed = result
            card = ensure_card_has_image(card, is_reversed)
            return card, is_reversed

        # Стратегия 5: Использовать карту по умолчанию
        logger.warning("Используем карту по умолчанию (Шут)")
        default_card = get_default_card()
        is_reversed = random.random() < 0.3
        default_card = ensure_card_has_image(default_card, is_reversed)
        return default_card, is_reversed

    except Exception as e:
        logger.error(f"Критическая ошибка при получении случайной карты: {e}")
        # Всегда возвращаем карту по умолчанию в случае ошибки
        default_card = get_default_card()
        is_reversed = random.random() < 0.3
        default_card = ensure_card_has_image(default_card, is_reversed)
        return default_card, is_reversed


def generate_and_update_image(card: Dict, is_reversed: bool) -> Dict:
    """
    Генерирует изображение для карты и обновляет его в базе данных.

    Args:
        card: Словарь с данными карты
        is_reversed: Флаг перевернутости карты

    Returns:
        Dict: Обновленный словарь с данными карты
    """
    try:
        # Импортируем функцию для генерации изображения
        from s3_utils import generate_card_image

        # Генерируем изображение
        image_url = generate_card_image(card['name'], is_reversed)

        if not image_url:
            logger.warning(f"Не удалось сгенерировать изображение для карты {card['name']}")
            return card

        logger.info(f"Сгенерировано изображение для карты {card['name']}: {image_url}")

        # Обновляем URL изображения в карте
        card['image_url'] = image_url

        # Если это карта из базы данных, обновляем её
        try:
            card_model = CardModel.get(card['key'])
            card_model.image_url = image_url
            card_model.save()
            logger.info(f"Обновлена запись в БД для карты {card['name']} с новым URL изображения")
        except Exception as db_error:
            logger.error(f"Ошибка при обновлении записи в БД для карты {card['name']}: {db_error}")

        return card
    except Exception as e:
        logger.error(f"Ошибка при генерации изображения для карты {card['name']}: {e}")
        return card


def check_image_availability(image_url: str, timeout: int = 5) -> bool:
    """
    Проверяет доступность изображения по URL.

    Args:
        image_url: URL изображения для проверки
        timeout: Таймаут запроса в секундах

    Returns:
        bool: True, если изображение доступно, иначе False
    """
    try:
        import requests
        response = requests.head(image_url, timeout=timeout)
        return response.status_code == 200
    except Exception as e:
        logger.error(f"Ошибка при проверке доступности изображения {image_url}: {e}")
        return False


def ensure_card_has_image(card: Dict, is_reversed: bool) -> Dict:
    """
    Проверяет, есть ли у карты изображение, и генерирует его при необходимости.

    Args:
        card: Словарь с данными карты
        is_reversed: Флаг перевернутости карты

    Returns:
        Dict: Обновленный словарь с данными карты
    """
    # Случай 1: У карты нет изображения
    if not card['image_url']:
        logger.info(f"У карты {card['name']} отсутствует изображение, пытаемся сгенерировать")
        return generate_and_update_image(card, is_reversed)

    # Случай 2: У карты есть изображение, но нужно проверить его доступность
    if not check_image_availability(card['image_url']):
        logger.warning(f"Изображение для карты {card['name']} недоступно, генерируем новое")
        return generate_and_update_image(card, is_reversed)

    # Изображение есть и оно доступно
    return card


def get_or_create_user(telegram_id: int) -> Optional[UserModel]:
    """
    Получает существующего пользователя или создает нового.

    Args:
        telegram_id: Telegram ID пользователя

    Returns:
        Optional[UserModel]: Объект пользователя или None при ошибке
    """
    try:
        try:
            return UserModel.get(telegram_id)
        except UserModel.DoesNotExist:
            # Создаем нового пользователя
            user = UserModel(telegram_id=telegram_id)
            user.save()
            logger.info(f"Создан новый пользователь с ID {telegram_id}")
            return user
    except Exception as e:
        logger.error(f"Ошибка при получении/создании пользователя {telegram_id}: {e}")
        return None


def create_daily_reading(telegram_id: int, card: Dict, is_reversed: bool) -> Optional[ReadingModel]:
    """
    Создает запись о ежедневном чтении.

    Args:
        telegram_id: Telegram ID пользователя
        card: Словарь с данными карты
        is_reversed: Флаг перевернутости карты

    Returns:
        Optional[ReadingModel]: Объект чтения или None при ошибке
    """
    try:
        cards_data = [{
            'card_id': card['key'],  # Используем ключ вместо id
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

        logger.info(f"Создано ежедневное чтение для пользователя {telegram_id}, карта: {card['name']}")
        return reading
    except Exception as e:
        logger.error(f"Ошибка при создании ежедневного чтения для пользователя {telegram_id}: {e}")
        return None


def get_daily_card(telegram_id: int) -> Optional[Dict]:
    """
    Получает ежедневную карту для пользователя.

    Args:
        telegram_id: Telegram ID пользователя

    Returns:
        dict: Словарь с данными о карте и чтении или None, если пользователь
              уже получал карту сегодня
    """
    # Получаем или создаем пользователя
    user = get_or_create_user(telegram_id)
    if not user:
        logger.error(f"Не удалось получить/создать пользователя {telegram_id}")
        return None

    # Проверяем, может ли пользователь получить ежедневную карту
    if not user.can_read_daily:
        logger.info(f"Пользователь {telegram_id} уже получал карту сегодня")
        return None

    # Получаем случайную карту
    try:
        card, is_reversed = get_random_card()
        if not card:
            logger.error(f"Не удалось получить случайную карту для пользователя {telegram_id}")
            return None

        # Создаем новое чтение
        reading = create_daily_reading(telegram_id, card, is_reversed)
        if not reading:
            logger.error(f"Не удалось создать чтение для пользователя {telegram_id}")
            return None

        # Обновляем время последнего чтения для пользователя
        try:
            user.last_reading_date = reading.timestamp
            user.save()
            logger.info(f"Обновлено время последнего чтения для пользователя {telegram_id}")
        except Exception as e:
            logger.error(f"Ошибка при обновлении времени последнего чтения для пользователя {telegram_id}: {e}")
            # Продолжаем выполнение, так как чтение уже создано

        return {
            'card': card,
            'is_reversed': is_reversed,
            'reading_id': reading.id
        }
    except Exception as e:
        logger.error(f"Ошибка при получении ежедневной карты для пользователя {telegram_id}: {e}")
        return None


def format_card_info(card_map) -> str:
    """
    Форматирует информацию о карте для отображения.

    Args:
        card_map: Объект карты из чтения

    Returns:
        str: Отформатированная строка с информацией о карте
    """
    card_info = f"{card_map.name}"
    if card_map.is_reversed:
        card_info += " (⚡️ перевернута)"
    return card_info


def format_reading_for_display(reading: ReadingModel) -> Dict:
    """
    Преобразует объект чтения в словарь для отображения.

    Args:
        reading: Объект чтения

    Returns:
        Dict: Словарь с данными чтения для отображения
    """
    cards_info = [format_card_info(card_map) for card_map in reading.cards]

    return {
        'id': reading.id,
        'timestamp': reading.timestamp,
        'layout_type': reading.layout_type,
        'question': reading.question,
        'cards': cards_info,
        'interpretation': reading.interpretation
    }


def get_user_reading_history(telegram_id: int, limit: int = 5) -> List[Dict]:
    """
    Получает историю чтений пользователя.

    Args:
        telegram_id: Telegram ID пользователя
        limit: Максимальное количество записей

    Returns:
        list: Список чтений, отсортированный по времени (сначала новые)
    """
    try:
        # Проверяем входные параметры
        if not isinstance(telegram_id, int) or telegram_id <= 0:
            logger.error(f"Некорректный telegram_id: {telegram_id}")
            return []

        if not isinstance(limit, int) or limit <= 0:
            logger.warning(f"Некорректный limit: {limit}, используем значение по умолчанию 5")
            limit = 5

        # Получаем чтения из базы данных
        try:
            readings = list(ReadingModel.scan(
                filter_condition=(ReadingModel.telegram_id == telegram_id),
                limit=limit
            ))
            logger.info(f"Получено {len(readings)} чтений для пользователя {telegram_id}")
        except Exception as scan_error:
            logger.error(f"Ошибка при сканировании чтений: {scan_error}")
            return []

        # Форматируем результаты
        results = [format_reading_for_display(reading) for reading in readings]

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
    # Проверяем входные параметры
    if not isinstance(telegram_id, int) or telegram_id <= 0:
        logger.error(f"Некорректный telegram_id: {telegram_id}")
        return False

    # Проверяем, что хотя бы одно из полей имени заполнено
    if username is None and first_name is None and last_name is None:
        logger.warning(f"Для пользователя {telegram_id} не указаны данные профиля")

    try:
        # Используем метод get_or_create для получения или создания пользователя
        user = UserModel.get_or_create(
            telegram_id=telegram_id,
            username=username,
            first_name=first_name,
            last_name=last_name
        )

        if user:
            logger.info(f"Пользователь {telegram_id} успешно зарегистрирован или обновлен")
            return True
        else:
            logger.error(f"Не удалось зарегистрировать пользователя {telegram_id}")
            return False

    except Exception as e:
        logger.error(f"Ошибка при регистрации пользователя {telegram_id}: {e}")
        return False
