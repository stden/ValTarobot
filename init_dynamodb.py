#!/usr/bin/env python3
"""
Скрипт для инициализации DynamoDB и заполнения всех таблиц начальными данными.
Создает все необходимые таблицы и заполняет их базовыми данными для работы Tarot Bot.
"""
import logging
import os
import time
import uuid
from datetime import datetime

import boto3

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
)
logger = logging.getLogger(__name__)

# Загрузка настроек AWS из переменных окружения
AWS_ACCESS_KEY_ID = os.environ.get('AWS_ACCESS_KEY_ID')
AWS_SECRET_ACCESS_KEY = os.environ.get('AWS_SECRET_ACCESS_KEY')
AWS_REGION = os.environ.get('AWS_REGION', 'eu-north-1')
AWS_DYNAMODB_ENDPOINT = os.environ.get('AWS_DYNAMODB_ENDPOINT', None)
DYNAMODB_TABLE_PREFIX = os.environ.get('DYNAMODB_TABLE_PREFIX', 'Tarot-')

# Список таблиц для создания
TABLES = [
    {
        'TableName': f'{DYNAMODB_TABLE_PREFIX}TarotCards',
        'KeySchema': [
            {'AttributeName': 'card_id', 'KeyType': 'HASH'}
        ],
        'AttributeDefinitions': [
            {'AttributeName': 'card_id', 'AttributeType': 'S'}
        ],
        'BillingMode': 'PAY_PER_REQUEST'
    },
    {
        'TableName': f'{DYNAMODB_TABLE_PREFIX}BotTexts',
        'KeySchema': [
            {'AttributeName': 'key', 'KeyType': 'HASH'}
        ],
        'AttributeDefinitions': [
            {'AttributeName': 'key', 'AttributeType': 'S'}
        ],
        'BillingMode': 'PAY_PER_REQUEST'
    },
    {
        'TableName': f'{DYNAMODB_TABLE_PREFIX}Users',
        'KeySchema': [
            {'AttributeName': 'telegram_id', 'KeyType': 'HASH'}
        ],
        'AttributeDefinitions': [
            {'AttributeName': 'telegram_id', 'AttributeType': 'N'}
        ],
        'BillingMode': 'PAY_PER_REQUEST'
    },
    {
        'TableName': f'{DYNAMODB_TABLE_PREFIX}Readings',
        'KeySchema': [
            {'AttributeName': 'reading_id', 'KeyType': 'HASH'}
        ],
        'AttributeDefinitions': [
            {'AttributeName': 'reading_id', 'AttributeType': 'S'},
            {'AttributeName': 'telegram_id', 'AttributeType': 'N'}
        ],
        'GlobalSecondaryIndexes': [
            {
                'IndexName': 'UserReadingsIndex',
                'KeySchema': [
                    {'AttributeName': 'telegram_id', 'KeyType': 'HASH'}
                ],
                'Projection': {
                    'ProjectionType': 'ALL'
                }
            }
        ],
        'BillingMode': 'PAY_PER_REQUEST'
    },
    {
        'TableName': f'{DYNAMODB_TABLE_PREFIX}Buttons',
        'KeySchema': [
            {'AttributeName': 'key', 'KeyType': 'HASH'}
        ],
        'AttributeDefinitions': [
            {'AttributeName': 'key', 'AttributeType': 'S'}
        ],
        'BillingMode': 'PAY_PER_REQUEST'
    },
    {
        'TableName': f'{DYNAMODB_TABLE_PREFIX}Payments',
        'KeySchema': [
            {'AttributeName': 'payment_id', 'KeyType': 'HASH'}
        ],
        'AttributeDefinitions': [
            {'AttributeName': 'payment_id', 'AttributeType': 'S'},
            {'AttributeName': 'telegram_id', 'AttributeType': 'N'}
        ],
        'GlobalSecondaryIndexes': [
            {
                'IndexName': 'UserPaymentsIndex',
                'KeySchema': [
                    {'AttributeName': 'telegram_id', 'KeyType': 'HASH'}
                ],
                'Projection': {
                    'ProjectionType': 'ALL'
                }
            }
        ],
        'BillingMode': 'PAY_PER_REQUEST'
    },
    {
        'TableName': f'{DYNAMODB_TABLE_PREFIX}OpenAIPrompts',
        'KeySchema': [
            {'AttributeName': 'prompt_id', 'KeyType': 'HASH'}
        ],
        'AttributeDefinitions': [
            {'AttributeName': 'prompt_id', 'AttributeType': 'S'}
        ],
        'BillingMode': 'PAY_PER_REQUEST'
    },
    {
        'TableName': f'{DYNAMODB_TABLE_PREFIX}UserMessages',
        'KeySchema': [
            {'AttributeName': 'message_id', 'KeyType': 'HASH'}
        ],
        'AttributeDefinitions': [
            {'AttributeName': 'message_id', 'AttributeType': 'S'},
            {'AttributeName': 'telegram_id', 'AttributeType': 'N'}
        ],
        'GlobalSecondaryIndexes': [
            {
                'IndexName': 'UserMessagesIndex',
                'KeySchema': [
                    {'AttributeName': 'telegram_id', 'KeyType': 'HASH'}
                ],
                'Projection': {
                    'ProjectionType': 'ALL'
                }
            }
        ],
        'BillingMode': 'PAY_PER_REQUEST'
    }
]


def get_dynamodb_client():
    """
    Создает и возвращает клиент DynamoDB.
    
    Returns:
        boto3.client: Клиент DynamoDB
    """
    # Используем локальную точку доступа DynamoDB
    return boto3.client('dynamodb', region_name='eu-north-1')


def get_dynamodb_resource():
    """
    Создает и возвращает ресурс DynamoDB.
    
    Returns:
        boto3.resource: Ресурс DynamoDB
    """
    # Используем локальную точку доступа DynamoDB
    return boto3.resource('dynamodb', region_name='eu-north-1')


def create_tables():
    """
    Создает таблицы DynamoDB, если они не существуют.
    
    Returns:
        list: Список созданных таблиц
    """
    dynamodb_client = get_dynamodb_client()
    created_tables = []

    # Получаем список существующих таблиц
    existing_tables = []
    response = dynamodb_client.list_tables()
    existing_tables.extend(response.get('TableNames', []))

    while 'LastEvaluatedTableName' in response:
        response = dynamodb_client.list_tables(
            ExclusiveStartTableName=response['LastEvaluatedTableName']
        )
        existing_tables.extend(response.get('TableNames', []))

    # Создаем таблицы
    for table_def in TABLES:
        table_name = table_def['TableName']

        if table_name in existing_tables:
            logger.info(f"Таблица {table_name} уже существует")
            continue

        logger.info(f"Создание таблицы {table_name}...")

        try:
            response = dynamodb_client.create_table(**table_def)
            logger.info(f"Таблица {table_name} создана")
            created_tables.append(table_name)

            # Ждем, пока таблица станет активной
            logger.info(f"Ожидание активации таблицы {table_name}...")
            waiter = dynamodb_client.get_waiter('table_exists')
            waiter.wait(TableName=table_name)
            logger.info(f"Таблица {table_name} активирована")
        except Exception as e:
            logger.error(f"Ошибка при создании таблицы {table_name}: {e}")

    return created_tables


def load_tarot_cards():
    """
    Загружает карты Таро в таблицу TarotCards.
    
    Returns:
        int: Количество загруженных карт
    """
    table_name = f'{DYNAMODB_TABLE_PREFIX}TarotCards'
    dynamodb = get_dynamodb_resource()
    table = dynamodb.Table(table_name)

    # Проверяем, есть ли уже карты в таблице
    try:
        response = table.scan(Select='COUNT')
        count = response.get('Count', 0)

        if count > 0:
            logger.info(f"В таблице {table_name} уже есть {count} карт")
            return count
    except Exception as e:
        logger.error(f"Ошибка при проверке таблицы {table_name}: {e}")
        return 0

    # Создаем стандартную колоду Таро
    cards = []

    # Старшие арканы (22 карты)
    major_arcana = [
        {"card_id": "major-0", "name": "Шут", "name_en": "The Fool", "arcana": "major", "suit": None, "value": 0,
         "description": "Начало пути, спонтанность, невинность, потенциал"},
        {"card_id": "major-1", "name": "Маг", "name_en": "The Magician", "arcana": "major", "suit": None, "value": 1,
         "description": "Мастерство, манипуляция энергиями, сознательное творчество"},
        {"card_id": "major-2", "name": "Верховная Жрица", "name_en": "The High Priestess", "arcana": "major",
         "suit": None, "value": 2, "description": "Интуиция, подсознание, тайные знания, внутренняя мудрость"},
        {"card_id": "major-3", "name": "Императрица", "name_en": "The Empress", "arcana": "major", "suit": None,
         "value": 3, "description": "Плодородие, материнство, изобилие, творческая энергия"},
        {"card_id": "major-4", "name": "Император", "name_en": "The Emperor", "arcana": "major", "suit": None,
         "value": 4, "description": "Власть, структура, контроль, отцовская фигура"},
        {"card_id": "major-5", "name": "Иерофант", "name_en": "The Hierophant", "arcana": "major", "suit": None,
         "value": 5, "description": "Традиция, социальный порядок, конформизм, образование"},
        {"card_id": "major-6", "name": "Влюбленные", "name_en": "The Lovers", "arcana": "major", "suit": None,
         "value": 6, "description": "Выбор, партнерство, любовь, гармония отношений"},
        {"card_id": "major-7", "name": "Колесница", "name_en": "The Chariot", "arcana": "major", "suit": None,
         "value": 7, "description": "Контроль, сила воли, победа, целеустремленность"},
        {"card_id": "major-8", "name": "Сила", "name_en": "Strength", "arcana": "major", "suit": None, "value": 8,
         "description": "Внутренняя сила, храбрость, убеждение, терпение"},
        {"card_id": "major-9", "name": "Отшельник", "name_en": "The Hermit", "arcana": "major", "suit": None,
         "value": 9, "description": "Самоанализ, поиск внутреннего света, одиночество, духовное просвещение"},
        {"card_id": "major-10", "name": "Колесо Фортуны", "name_en": "Wheel of Fortune", "arcana": "major",
         "suit": None, "value": 10, "description": "Судьба, цикличность, поворотный момент, возможности"},
        {"card_id": "major-11", "name": "Справедливость", "name_en": "Justice", "arcana": "major", "suit": None,
         "value": 11, "description": "Равновесие, справедливость, истина, законность"},
        {"card_id": "major-12", "name": "Повешенный", "name_en": "The Hanged Man", "arcana": "major", "suit": None,
         "value": 12, "description": "Жертвенность, выжидание, новая перспектива, переосмысление"},
        {"card_id": "major-13", "name": "Смерть", "name_en": "Death", "arcana": "major", "suit": None, "value": 13,
         "description": "Трансформация, окончание цикла, перемены, новые начинания"},
        {"card_id": "major-14", "name": "Умеренность", "name_en": "Temperance", "arcana": "major", "suit": None,
         "value": 14, "description": "Баланс, умеренность, терпение, объединение противоположностей"},
        {"card_id": "major-15", "name": "Дьявол", "name_en": "The Devil", "arcana": "major", "suit": None, "value": 15,
         "description": "Материальность, зависимость, теневая сторона, ограничения"},
        {"card_id": "major-16", "name": "Башня", "name_en": "The Tower", "arcana": "major", "suit": None, "value": 16,
         "description": "Внезапное изменение, разрушение, откровение, освобождение"},
        {"card_id": "major-17", "name": "Звезда", "name_en": "The Star", "arcana": "major", "suit": None, "value": 17,
         "description": "Надежда, вдохновение, душевное спокойствие, духовность"},
        {"card_id": "major-18", "name": "Луна", "name_en": "The Moon", "arcana": "major", "suit": None, "value": 18,
         "description": "Иллюзии, тайны, подсознание, неясность"},
        {"card_id": "major-19", "name": "Солнце", "name_en": "The Sun", "arcana": "major", "suit": None, "value": 19,
         "description": "Радость, успех, процветание, жизненная энергия"},
        {"card_id": "major-20", "name": "Суд", "name_en": "Judgement", "arcana": "major", "suit": None, "value": 20,
         "description": "Возрождение, пробуждение, осознание, решение"},
        {"card_id": "major-21", "name": "Мир", "name_en": "The World", "arcana": "major", "suit": None, "value": 21,
         "description": "Завершение, целостность, достижение, гармония"}
    ]

    # Младшие арканы (56 карт)

    # Жезлы (Wands) - 14 карт
    wands_cards = []
    for i in range(1, 11):
        card = {
            "card_id": f"wands-{i}",
            "name": f"{i} Жезлов",
            "name_en": f"{i} of Wands",
            "arcana": "minor",
            "suit": "wands",
            "value": i,
        }
        if i == 1:
            card["description"] = "Творческий потенциал, начало нового предприятия, вдохновение"
        elif i == 2:
            card["description"] = "Планирование, ожидание результатов, личное открытие"
        elif i == 3:
            card["description"] = "Прогресс, рост, расширение, первые результаты"
        elif i == 4:
            card["description"] = "Праздник, гармония, стабильность в действиях"
        elif i == 5:
            card["description"] = "Конфликт, борьба, конкуренция, амбиции"
        elif i == 6:
            card["description"] = "Победа, успех, публичное признание, гордость"
        elif i == 7:
            card["description"] = "Оборона, устойчивость, преодоление препятствий"
        elif i == 8:
            card["description"] = "Быстрое движение, скорость, срочность, путешествие"
        elif i == 9:
            card["description"] = "Устойчивость, готовность к бою, сила позиции"
        elif i == 10:
            card["description"] = "Давление, бремя, стресс, избыточная ответственность"
        wands_cards.append(card)

    # Придворные карты Жезлов
    wands_court = [
        {"card_id": "wands-page", "name": "Паж Жезлов", "name_en": "Page of Wands", "arcana": "minor", "suit": "wands",
         "value": 11, "description": "Юный энтузиазм, творческий потенциал, начало проекта"},
        {"card_id": "wands-knight", "name": "Рыцарь Жезлов", "name_en": "Knight of Wands", "arcana": "minor",
         "suit": "wands", "value": 12, "description": "Энергия, страсть, быстрое действие, энтузиазм"},
        {"card_id": "wands-queen", "name": "Королева Жезлов", "name_en": "Queen of Wands", "arcana": "minor",
         "suit": "wands", "value": 13, "description": "Созидательная энергия, яркость, уверенность, харизма"},
        {"card_id": "wands-king", "name": "Король Жезлов", "name_en": "King of Wands", "arcana": "minor",
         "suit": "wands", "value": 14, "description": "Лидерство, видение, творческая мощь, авторитет"}
    ]
    wands_cards.extend(wands_court)

    # Чаши (Cups) - 14 карт
    cups_cards = []
    for i in range(1, 11):
        card = {
            "card_id": f"cups-{i}",
            "name": f"{i} Чаш",
            "name_en": f"{i} of Cups",
            "arcana": "minor",
            "suit": "cups",
            "value": i,
        }
        if i == 1:
            card["description"] = "Новые эмоции, интуиция, любовь, творчество"
        elif i == 2:
            card["description"] = "Партнерство, совместимость, влечение, равновесие"
        elif i == 3:
            card["description"] = "Празднование, дружба, радость, гармония"
        elif i == 4:
            card["description"] = "Скука, разочарование, апатия, переоценка"
        elif i == 5:
            card["description"] = "Потеря, сожаление, печаль, сосредоточенность на негативе"
        elif i == 6:
            card["description"] = "Детская радость, ностальгия, воспоминания, забота"
        elif i == 7:
            card["description"] = "Множество выборов, иллюзии, мечтательность, фантазии"
        elif i == 8:
            card["description"] = "Уход, отказ, поиск более глубокого смысла"
        elif i == 9:
            card["description"] = "Эмоциональное удовлетворение, достаток, исполнение желаний"
        elif i == 10:
            card["description"] = "Эмоциональное изобилие, семейное счастье, гармония"
        cups_cards.append(card)

    # Придворные карты Чаш
    cups_court = [
        {"card_id": "cups-page", "name": "Паж Чаш", "name_en": "Page of Cups", "arcana": "minor", "suit": "cups",
         "value": 11, "description": "Эмоциональное начало, творчество, послание о любви"},
        {"card_id": "cups-knight", "name": "Рыцарь Чаш", "name_en": "Knight of Cups", "arcana": "minor", "suit": "cups",
         "value": 12, "description": "Романтика, обаяние, воображение, движение к чувствам"},
        {"card_id": "cups-queen", "name": "Королева Чаш", "name_en": "Queen of Cups", "arcana": "minor", "suit": "cups",
         "value": 13, "description": "Эмпатия, интуиция, эмоциональная глубина, заботливость"},
        {"card_id": "cups-king", "name": "Король Чаш", "name_en": "King of Cups", "arcana": "minor", "suit": "cups",
         "value": 14, "description": "Эмоциональный контроль, дипломатия, баланс, мудрость"}
    ]
    cups_cards.extend(cups_court)

    # Мечи (Swords) - 14 карт
    swords_cards = []
    for i in range(1, 11):
        card = {
            "card_id": f"swords-{i}",
            "name": f"{i} Мечей",
            "name_en": f"{i} of Swords",
            "arcana": "minor",
            "suit": "swords",
            "value": i,
        }
        if i == 1:
            card["description"] = "Ясность мысли, прорыв, новое видение, интеллект"
        elif i == 2:
            card["description"] = "Решение, выбор, затруднение, компромисс"
        elif i == 3:
            card["description"] = "Разрыв, печаль, разочарование, трудное решение"
        elif i == 4:
            card["description"] = "Отдых, восстановление, медитация, размышление"
        elif i == 5:
            card["description"] = "Конфликт, напряжение, борьба, поражение"
        elif i == 6:
            card["description"] = "Переходный период, неохотное движение, выздоровление"
        elif i == 7:
            card["description"] = "Обман, скрытность, стратегия, хитрость"
        elif i == 8:
            card["description"] = "Заблуждение, чувство ловушки, ограничения, изоляция"
        elif i == 9:
            card["description"] = "Тревога, беспокойство, ночные страхи, отчаяние"
        elif i == 10:
            card["description"] = "Болезненное окончание, предательство, потеря"
        swords_cards.append(card)

    # Придворные карты Мечей
    swords_court = [
        {"card_id": "swords-page", "name": "Паж Мечей", "name_en": "Page of Swords", "arcana": "minor",
         "suit": "swords", "value": 11, "description": "Любопытство, ясное мышление, наблюдательность, бдительность"},
        {"card_id": "swords-knight", "name": "Рыцарь Мечей", "name_en": "Knight of Swords", "arcana": "minor",
         "suit": "swords", "value": 12, "description": "Амбиции, скорость, интеллектуальная агрессия, действие"},
        {"card_id": "swords-queen", "name": "Королева Мечей", "name_en": "Queen of Swords", "arcana": "minor",
         "suit": "swords", "value": 13, "description": "Независимость, ясная мысль, интеллект, прямота"},
        {"card_id": "swords-king", "name": "Король Мечей", "name_en": "King of Swords", "arcana": "minor",
         "suit": "swords", "value": 14, "description": "Авторитет, анализ, логика, справедливость"}
    ]
    swords_cards.extend(swords_court)

    # Пентакли (Pentacles) - 14 карт
    pentacles_cards = []
    for i in range(1, 11):
        card = {
            "card_id": f"pentacles-{i}",
            "name": f"{i} Пентаклей",
            "name_en": f"{i} of Pentacles",
            "arcana": "minor",
            "suit": "pentacles",
            "value": i,
        }
        if i == 1:
            card["description"] = "Новые возможности, материальный успех, начало благосостояния"
        elif i == 2:
            card["description"] = "Баланс, адаптация, управление ресурсами, терпение"
        elif i == 3:
            card["description"] = "Мастерство, рост, сотрудничество, начало достатка"
        elif i == 4:
            card["description"] = "Безопасность, консерватизм, контроль, жадность"
        elif i == 5:
            card["description"] = "Материальные трудности, бедность, изоляция, беспокойство"
        elif i == 6:
            card["description"] = "Щедрость, помощь, благотворительность, обучение"
        elif i == 7:
            card["description"] = "Настойчивость, планирование, труд, инвестиции"
        elif i == 8:
            card["description"] = "Усердие, трудолюбие, детали, результаты"
        elif i == 9:
            card["description"] = "Изобилие, роскошь, самодостаточность, материальный комфорт"
        elif i == 10:
            card["description"] = "Финансовая стабильность, семейное благополучие, наследие"
        pentacles_cards.append(card)

    # Придворные карты Пентаклей
    pentacles_court = [
        {"card_id": "pentacles-page", "name": "Паж Пентаклей", "name_en": "Page of Pentacles", "arcana": "minor",
         "suit": "pentacles", "value": 11, "description": "Учение, исследование, новые материальные начинания"},
        {"card_id": "pentacles-knight", "name": "Рыцарь Пентаклей", "name_en": "Knight of Pentacles", "arcana": "minor",
         "suit": "pentacles", "value": 12, "description": "Ответственность, усердие, надежность, терпение"},
        {"card_id": "pentacles-queen", "name": "Королева Пентаклей", "name_en": "Queen of Pentacles", "arcana": "minor",
         "suit": "pentacles", "value": 13,
         "description": "Изобилие, практичность, домашний уют, материальная безопасность"},
        {"card_id": "pentacles-king", "name": "Король Пентаклей", "name_en": "King of Pentacles", "arcana": "minor",
         "suit": "pentacles", "value": 14, "description": "Богатство, бизнес, лидерство, финансовая надежность"}
    ]
    pentacles_cards.extend(pentacles_court)

    # Собираем всю колоду
    cards.extend(major_arcana)
    cards.extend(wands_cards)
    cards.extend(cups_cards)
    cards.extend(swords_cards)
    cards.extend(pentacles_cards)

    # Добавляем URL для изображений
    for card in cards:
        card["image_url"] = f"https://example.com/tarot/images/{card['card_id']}.jpg"
        card["img_reverse_url"] = f"https://example.com/tarot/images/{card['card_id']}_reversed.jpg"
        card["keywords"] = card["description"].split(", ")
        card["description_long"] = f"Подробное описание карты {card['name']}. {card['description']}"
        card[
            "description_reversed"] = f"Значение {card['name']} в перевернутом положении: противоположность основного значения"
        card["created_at"] = datetime.now().isoformat()
        card["updated_at"] = datetime.now().isoformat()

    # Загружаем карты в таблицу
    count = 0
    for card in cards:
        try:
            table.put_item(Item=card)
            count += 1
            logger.info(f"Загружена карта: {card['name']}")
        except Exception as e:
            logger.error(f"Ошибка при загрузке карты {card['name']}: {e}")

    logger.info(f"Загружено {count} карт Таро в таблицу {table_name}")
    return count


def load_bot_texts():
    """
    Загружает тексты бота в таблицу BotTexts.
    
    Returns:
        int: Количество загруженных текстов
    """
    table_name = f'{DYNAMODB_TABLE_PREFIX}BotTexts'
    dynamodb = get_dynamodb_resource()
    table = dynamodb.Table(table_name)

    # Проверяем, есть ли уже тексты в таблице
    try:
        response = table.scan(Select='COUNT')
        count = response.get('Count', 0)

        if count > 0:
            logger.info(f"В таблице {table_name} уже есть {count} текстов")
            return count
    except Exception as e:
        logger.error(f"Ошибка при проверке таблицы {table_name}: {e}")
        return 0

    # Основные тексты для бота
    texts = [
        {"key": "start_message",
         "text": "Привет! 👋 Я Валерия, ваш персональный таролог. Готова помочь вам разобраться в жизненных ситуациях с помощью карт Таро! Выберите интересующий вас расклад или напишите свой вопрос."},
        {"key": "help_text",
         "text": "🔮 <b>Как пользоваться ботом:</b>\n\n• Напишите свой вопрос или используйте команды\n• Выберите подходящий расклад\n• Получите трактовку карт с рекомендациями\n\n<b>Доступные команды:</b>\n/start - Начать работу с ботом\n/help - Показать эту справку\n/daily - Карта дня\n/history - История раскладов\n/complex - Комплексный расклад\n/advanced - Продвинутые расклады\n\n<b>Примеры вопросов:</b>\n• Что меня ждет в отношениях?\n• Как мне добиться повышения на работе?\n• Стоит ли менять место жительства?"},
        {"key": "not_understood",
         "text": "Извините, я не совсем поняла ваш запрос 🤔. Пожалуйста, выберите команду из меню или задайте более конкретный вопрос."},
        {"key": "daily_card",
         "text": "Ваша карта дня: {card_name}\n\n{card_description}\n\nКлючевые аспекты на сегодня:\n• {keyword1}\n• {keyword2}\n• {keyword3}"},
        {"key": "getting_daily", "text": "🔮 Выбираю вашу карту дня..."},
        {"key": "daily_unavailable",
         "text": "⚠️ Вы уже получили карту дня сегодня. Новая карта будет доступна завтра! Хотите получить расширенное толкование сегодняшней карты?"},
        {"key": "three_card_reading",
         "text": "🔮 <b>Расклад на три карты: {question}</b>\n\n<b>Прошлое:</b> {past_card}\n{past_description}\n\n<b>Настоящее:</b> {present_card}\n{present_description}\n\n<b>Будущее:</b> {future_card}\n{future_description}\n\n<b>Общая интерпретация:</b>\n{interpretation}"},
        {"key": "threecardheader", "text": "🔮 <b>Расклад на три карты: {question}</b>"},
        {"key": "cardmeaningformat", "text": "<b>{position}:</b> {card_name}\n{description}"},
        {"key": "choose_reading_type", "text": "Выберите тип расклада:"},
        {"key": "enter_question", "text": "Пожалуйста, опишите ваш вопрос или ситуацию для расклада:"},
        {"key": "complex_reading_intro",
         "text": "🔮 <b>Комплексный расклад Таро</b>\n\nЭтот расклад даст глубокий анализ вашей ситуации и подробные рекомендации. Стоимость: {price} руб.\n\nВ расклад входит:\n• Подробный анализ 5-7 карт\n• Персонализированная интерпретация\n• Конкретные рекомендации\n• Ответы на уточняющие вопросы"},
        {"key": "payment_instructions",
         "text": "Для оплаты расклада нажмите кнопку «Оплатить» ниже. После подтверждения оплаты, я сразу приступлю к раскладу."},
        {"key": "payment_success", "text": "✅ Оплата успешно получена! Приступаю к вашему раскладу..."},
        {"key": "payment_error",
         "text": "❌ Произошла ошибка при оплате. Пожалуйста, попробуйте еще раз или свяжитесь с поддержкой."},
        {"key": "reading_history_empty", "text": "У вас пока нет сохраненных раскладов."},
        {"key": "reading_history_intro", "text": "📚 <b>Ваши последние расклады:</b>"},
        {"key": "advanced_layout_intro",
         "text": "🔮 <b>Продвинутые расклады Таро</b>\n\nВыберите тип расклада из списка ниже:"},
        {"key": "celtic_cross_intro",
         "text": "🔮 <b>Кельтский Крест</b>\n\nКлассический десятикарточный расклад, дающий полную картину ситуации. Идеален для сложных вопросов и глубокого понимания проблемы."},
        {"key": "three_card_intro",
         "text": "🔮 <b>Расклад на три карты</b>\n\nКлассический расклад показывающий влияние прошлого, текущую ситуацию и возможное будущее. Простой, но информативный."},
        {"key": "openaidailyenhanced",
         "text": "✨ <b>Расширенное толкование карты дня</b> ✨\n\nВаша карта: <b>{card_name}</b>\n\n{enhanced_interpretation}\n\n<b>Рекомендации на сегодня:</b>\n{recommendations}"},
        {"key": "open_ai_daily_enhanced",
         "text": "✨ <b>Расширенное толкование карты дня</b> ✨\n\nВаша карта: <b>{card_name}</b>\n\n{enhanced_interpretation}\n\n<b>Рекомендации на сегодня:</b>\n{recommendations}"},
    ]

    # Загружаем тексты в таблицу
    count = 0
    for text_item in texts:
        try:
            text_item["created_at"] = datetime.now().isoformat()
            text_item["updated_at"] = datetime.now().isoformat()
            table.put_item(Item=text_item)
            count += 1
            logger.info(f"Загружен текст: {text_item['key']}")
        except Exception as e:
            logger.error(f"Ошибка при загрузке текста {text_item['key']}: {e}")

    logger.info(f"Загружено {count} текстов бота в таблицу {table_name}")
    return count


def load_buttons():
    """
    Загружает тексты кнопок в таблицу Buttons.
    
    Returns:
        int: Количество загруженных кнопок
    """
    table_name = f'{DYNAMODB_TABLE_PREFIX}Buttons'
    dynamodb = get_dynamodb_resource()
    table = dynamodb.Table(table_name)

    # Проверяем, есть ли уже кнопки в таблице
    try:
        response = table.scan(Select='COUNT')
        count = response.get('Count', 0)

        if count > 0:
            logger.info(f"В таблице {table_name} уже есть {count} кнопок")
            return count
    except Exception as e:
        logger.error(f"Ошибка при проверке таблицы {table_name}: {e}")
        return 0

    # Основные кнопки для бота
    buttons = [
        {"key": "daily_card", "text": "🎴 Карта дня", "is_visible": True},
        {"key": "three_card", "text": "🔮 Расклад на три карты", "is_visible": True},
        {"key": "celtic_cross", "text": "✝️ Кельтский крест", "is_visible": True},
        {"key": "complex_reading", "text": "📊 Комплексный расклад", "is_visible": True},
        {"key": "history", "text": "📚 История раскладов", "is_visible": True},
        {"key": "help", "text": "❓ Помощь", "is_visible": True},
        {"key": "cancel", "text": "❌ Отмена", "is_visible": True},
        {"key": "pay", "text": "💳 Оплатить", "is_visible": True},
        {"key": "back", "text": "⬅️ Назад", "is_visible": True},
        {"key": "enhanced_daily", "text": "✨ Расширенное толкование", "is_visible": True},
        {"key": "skip", "text": "⏭️ Пропустить", "is_visible": True},
        {"key": "share", "text": "📤 Поделиться", "is_visible": True},
        {"key": "continue", "text": "➡️ Продолжить", "is_visible": True},
        {"key": "retry", "text": "🔄 Попробовать снова", "is_visible": True},
        {"key": "profile", "text": "👤 Профиль", "is_visible": True},
        {"key": "settings", "text": "⚙️ Настройки", "is_visible": True},
        {"key": "yes", "text": "✅ Да", "is_visible": True},
        {"key": "no", "text": "❌ Нет", "is_visible": True},
    ]

    # Загружаем кнопки в таблицу
    count = 0
    for button in buttons:
        try:
            button["created_at"] = datetime.now().isoformat()
            button["updated_at"] = datetime.now().isoformat()
            table.put_item(Item=button)
            count += 1
            logger.info(f"Загружена кнопка: {button['key']}")
        except Exception as e:
            logger.error(f"Ошибка при загрузке кнопки {button['key']}: {e}")

    logger.info(f"Загружено {count} кнопок в таблицу {table_name}")
    return count


def load_openai_prompts():
    """
    Загружает промпты OpenAI в таблицу OpenAIPrompts.
    
    Returns:
        int: Количество загруженных промптов
    """
    table_name = f'{DYNAMODB_TABLE_PREFIX}OpenAIPrompts'
    dynamodb = get_dynamodb_resource()
    table = dynamodb.Table(table_name)

    # Проверяем, есть ли уже промпты в таблице
    try:
        response = table.scan(Select='COUNT')
        count = response.get('Count', 0)

        if count > 0:
            logger.info(f"В таблице {table_name} уже есть {count} промптов")
            return count
    except Exception as e:
        logger.error(f"Ошибка при проверке таблицы {table_name}: {e}")
        return 0

    # Основные промпты для OpenAI
    prompts = [
        {
            "prompt_id": "daily_card_interpretation",
            "title": "Интерпретация карты дня",
            "prompt_text": """Ты - опытный таролог с глубоким пониманием карт Таро. Опираясь на информацию о карте, создай глубокую и персонализированную интерпретацию карты дня.

Карта: {{card_name}}
Основное значение: {{card_description}}
Ключевые слова: {{card_keywords}}
Имя пользователя: {{user_name}}
Пол пользователя: {{user_gender}}

Твой ответ должен включать:
1. Краткое описание энергии карты (1-2 предложения)
2. Как эта карта может проявиться в течение дня
3. На что обратить особое внимание
4. 2-3 конкретные рекомендации на день

Используй дружелюбный, поддерживающий тон. Включи эмоджи для визуального разделения текста. Ответ должен быть структурированным, но не слишком формальным - как будто опытный таролог разговаривает с клиентом.

Обращайся к пользователю соответственно его полу. Ограничь ответ максимум 250 словами.""",
            "system_prompt": "Ты - опытный таролог с глубоким пониманием символизма карт Таро. Твоя задача - давать точные, понятные и полезные интерпретации карт. Используй дружелюбный, но профессиональный тон.",
            "model": "gpt-4",
            "temperature": 0.7,
            "max_tokens": 500
        },
        {
            "prompt_id": "three_card_reading",
            "title": "Интерпретация расклада на три карты",
            "prompt_text": """Ты - опытный таролог. Опираясь на расклад трех карт Таро, создай глубокую и персонализированную интерпретацию для заданного вопроса.

Вопрос: {{question}}
Карта прошлого: {{past_card}} - {{past_description}}
Карта настоящего: {{present_card}} - {{present_description}}
Карта будущего: {{future_card}} - {{future_description}}
Имя пользователя: {{user_name}}
Пол пользователя: {{user_gender}}

Твой ответ должен включать:
1. Анализ каждой карты в контексте своей позиции (прошлое, настоящее, будущее)
2. Как карты взаимодействуют друг с другом
3. Общее повествование, связывающее все три карты в единую историю
4. 2-3 конкретные рекомендации для пользователя

Используй дружелюбный и поддерживающий тон. Включи эмоджи для визуального разделения текста. Ответ должен быть структурированным, но не сухим - как будто опытный таролог разговаривает с клиентом.

Обращайся к пользователю соответственно его полу. Ограничь общую интерпретацию максимум 350 словами.""",
            "system_prompt": "Ты - опытный таролог с глубоким пониманием символизма карт Таро. Твоя задача - давать точные, понятные и полезные интерпретации раскладов. Используй дружелюбный, но профессиональный тон.",
            "model": "gpt-4",
            "temperature": 0.7,
            "max_tokens": 800
        },
        {
            "prompt_id": "celtic_cross_reading",
            "title": "Интерпретация Кельтского креста",
            "prompt_text": """Ты - опытный таролог. Опираясь на расклад Кельтского креста, создай глубокую и персонализированную интерпретацию для заданного вопроса.

Вопрос: {{question}}
1. Настоящее (центр): {{card1}} - {{desc1}}
2. Влияние (поперек): {{card2}} - {{desc2}}
3. Основа (снизу): {{card3}} - {{desc3}}
4. Прошлое (слева): {{card4}} - {{desc4}}
5. Возможное будущее (сверху): {{card5}} - {{desc5}}
6. Грядущее (справа): {{card6}} - {{desc6}}
7. Ваше отношение (снизу справа): {{card7}} - {{desc7}}
8. Внешнее влияние (снизу слева): {{card8}} - {{desc8}}
9. Надежды и страхи (сверху слева): {{card9}} - {{desc9}}
10. Итог (сверху справа): {{card10}} - {{desc10}}
Имя пользователя: {{user_name}}
Пол пользователя: {{user_gender}}

Создай подробный анализ расклада, включая:
1. Краткое вступление о текущей энергии расклада
2. Анализ взаимодействия центральных карт (1 и 2)
3. Анализ временной линии (прошлое, настоящее, будущее)
4. Влияние внутренних и внешних факторов
5. Анализ итоговой карты и общий прогноз
6. 3-4 конкретные рекомендации

Ответ должен быть структурированным, но читаться как связное повествование. Используй эмоджи для визуального разделения текста. Обращайся к пользователю соответственно его полу.

Ограничь ответ максимум 600 словами.""",
            "system_prompt": "Ты - опытный таролог с глубоким пониманием символизма карт Таро. Твоя задача - давать точные, понятные и полезные интерпретации сложных раскладов. Используй дружелюбный, но профессиональный тон.",
            "model": "gpt-4",
            "temperature": 0.7,
            "max_tokens": 1000
        },
        {
            "prompt_id": "complex_reading",
            "title": "Комплексный расклад",
            "prompt_text": """Ты - опытный таролог и профессиональный аналитик Таро. Опираясь на выпавшие карты, создай глубокий комплексный анализ для заданного вопроса.

Вопрос: {{question}}
Выпавшие карты:
{{cards_with_positions}}
Имя пользователя: {{user_name}}
Пол пользователя: {{user_gender}}

Создай детальный премиум-анализ расклада, включающий:

1. 🌟 **Общий обзор энергий расклада**
   - Краткое резюме основных тем и энергий
   - Ключевые инсайты о ситуации

2. 📊 **Подробный анализ каждой карты**
   - Значение карты в контексте позиции
   - Как карта влияет на общую ситуацию
   - Взаимодействие с другими картами

3. 🧠 **Психологический анализ**
   - Подсознательные мотивы и скрытые факторы
   - Эмоциональные паттерны, влияющие на ситуацию

4. 🛣️ **Прогноз развития ситуации**
   - Наиболее вероятный сценарий развития
   - Потенциальные препятствия и возможности

5. 💎 **Персональные рекомендации**
   - 4-5 конкретных, практических советов
   - Действия, которые следует избегать
   - Оптимальные временные рамки для действий

Формат ответа должен быть премиальным - как подробная письменная консультация профессионального таролога высокого уровня. Используй богатый язык, метафоры и образы. Включай эмоджи для визуального структурирования.

Обращайся к пользователю соответственно его полу. Ответ должен быть глубоким, но понятным.""",
            "system_prompt": "Ты - ведущий эксперт по Таро с более чем 20-летним опытом. Твои интерпретации ценятся за глубину анализа, точность и практическую применимость. Создавай премиальные, детальные и персонализированные интерпретации, которые отражают высочайший уровень экспертизы в области Таро.",
            "model": "gpt-4",
            "temperature": 0.7,
            "max_tokens": 1500
        },
        {
            "prompt_id": "enhanced_daily_card",
            "title": "Расширенное толкование карты дня",
            "prompt_text": """Ты - опытный таролог с глубоким пониманием карт Таро. Создай расширенное персонализированное толкование карты дня.

Карта: {{card_name}}
Основное значение: {{card_description}}
Ключевые слова: {{card_keywords}}
Имя пользователя: {{user_name}}
Пол пользователя: {{user_gender}}

Твой ответ должен включать:

1. 🌟 **Глубокий анализ символизма карты**
   - Детальное описание визуальных элементов
   - Эзотерический и архетипический смысл

2. 🔮 **Персонализированная интерпретация**
   - Как энергия карты может проявиться в различных сферах жизни (работа, отношения, личностный рост)
   - Скрытые возможности и предупреждения

3. 🧘 **Духовные аспекты**
   - Какой духовный урок несет карта
   - Связь с внутренним развитием

4. 🌈 **Подробные рекомендации на день**
   - 5-6 конкретных, практичных советов
   - Аффирмации или мантры, связанные с энергией карты
   - Практика или медитация для усиления позитивных аспектов карты

Используй богатый, образный язык. Включай эмоджи для визуального структурирования. Обращайся к пользователю соответственно его полу.

Это премиум-контент, который должен быть значительно глубже и информативнее стандартного толкования карты дня.""",
            "system_prompt": "Ты - высококвалифицированный таролог-эксперт. Твоя задача - создавать глубокие, многослойные интерпретации карт Таро с акцентом на практическую применимость и духовную мудрость. Твои толкования должны сочетать классическую символику с современным психологическим подходом.",
            "model": "gpt-4",
            "temperature": 0.7,
            "max_tokens": 1000
        },
        {
            "prompt_id": "command_handler",
            "title": "Обработчик команд",
            "prompt_text": """Проанализируй сообщение пользователя и определи, какую команду или действие нужно выполнить.

Сообщение пользователя: {{user_message}}
Имя пользователя: {{user_name}}
Пол пользователя: {{user_gender}}

Доступные команды и действия:
- Карта дня (/daily) - Показывает дневную карту таро
- Расклад на три карты - Начинает процесс расклада на прошлое, настоящее и будущее
- Кельтский крест - Начинает процесс расклада "Кельтский крест"
- Комплексный расклад (/complex) - Предлагает платный подробный расклад
- История раскладов (/history) - Показывает историю предыдущих раскладов
- Помощь (/help) - Показывает справку по использованию бота
- Отмена - Отменяет текущий процесс
- Общий вопрос - Если сообщение содержит вопрос, который не относится к командам

Определи, какую команду или действие нужно выполнить. Если сообщение можно интерпретировать как вопрос для расклада, определи, какой тип расклада лучше всего подойдет для этого вопроса (три карты, кельтский крест или комплексный).

Ответь только одним словом или фразой из списка:
- daily
- three_card
- celtic_cross
- complex
- history
- help
- cancel
- question_three_card (если это вопрос, подходящий для расклада на три карты)
- question_celtic (если это сложный вопрос, подходящий для кельтского креста)
- question_complex (если это очень сложный вопрос, требующий комплексного расклада)
- not_understood (если не понятно, что пользователь хочет)""",
            "system_prompt": "Ты - аналитический модуль для таро-бота. Твоя задача - точно определять намерения пользователя из их сообщений и классифицировать их в соответствии с доступными командами и функциями бота. Будь точным в своем анализе.",
            "model": "gpt-3.5-turbo",
            "temperature": 0.3,
            "max_tokens": 50
        }
    ]

    # Загружаем промпты в таблицу
    count = 0
    for prompt in prompts:
        try:
            prompt["created_at"] = datetime.now().isoformat()
            prompt["updated_at"] = datetime.now().isoformat()
            table.put_item(Item=prompt)
            count += 1
            logger.info(f"Загружен промпт: {prompt['prompt_id']}")
        except Exception as e:
            logger.error(f"Ошибка при загрузке промпта {prompt['prompt_id']}: {e}")

    logger.info(f"Загружено {count} промптов OpenAI в таблицу {table_name}")
    return count


def load_test_users():
    """
    Загружает тестовых пользователей в таблицу Users.
    
    Returns:
        int: Количество загруженных пользователей
    """
    table_name = f'{DYNAMODB_TABLE_PREFIX}Users'
    dynamodb = get_dynamodb_resource()
    table = dynamodb.Table(table_name)

    # Проверяем, есть ли уже пользователи в таблице
    try:
        response = table.scan(Select='COUNT')
        count = response.get('Count', 0)

        if count > 0:
            logger.info(f"В таблице {table_name} уже есть {count} пользователей")
            return count
    except Exception as e:
        logger.error(f"Ошибка при проверке таблицы {table_name}: {e}")
        return 0

    # Тестовые пользователи
    users = [
        {
            "telegram_id": 123456789,
            "username": "test_user1",
            "first_name": "Иван",
            "last_name": "Тестов",
            "gender": "male",
            "language_code": "ru",
            "is_premium": False,
            "daily_card_last_date": "2025-04-15",
            "readings_count": 5,
            "first_seen": "2025-03-01T12:00:00",
            "last_seen": "2025-04-15T15:30:00",
        },
        {
            "telegram_id": 987654321,
            "username": "test_user2",
            "first_name": "Мария",
            "last_name": "Тестова",
            "gender": "female",
            "language_code": "ru",
            "is_premium": True,
            "daily_card_last_date": "2025-04-15",
            "readings_count": 10,
            "first_seen": "2025-03-15T12:00:00",
            "last_seen": "2025-04-15T16:45:00",
        }
    ]

    # Загружаем пользователей в таблицу
    count = 0
    for user in users:
        try:
            user["created_at"] = datetime.now().isoformat()
            user["updated_at"] = datetime.now().isoformat()
            table.put_item(Item=user)
            count += 1
            logger.info(f"Загружен пользователь: {user['first_name']} {user['last_name']} ({user['telegram_id']})")
        except Exception as e:
            logger.error(f"Ошибка при загрузке пользователя {user['telegram_id']}: {e}")

    logger.info(f"Загружено {count} тестовых пользователей в таблицу {table_name}")
    return count


def load_test_readings():
    """
    Загружает тестовые чтения в таблицу Readings.
    
    Returns:
        int: Количество загруженных чтений
    """
    table_name = f'{DYNAMODB_TABLE_PREFIX}Readings'
    dynamodb = get_dynamodb_resource()
    table = dynamodb.Table(table_name)

    # Проверяем, есть ли уже чтения в таблице
    try:
        response = table.scan(Select='COUNT')
        count = response.get('Count', 0)

        if count > 0:
            logger.info(f"В таблице {table_name} уже есть {count} чтений")
            return count
    except Exception as e:
        logger.error(f"Ошибка при проверке таблицы {table_name}: {e}")
        return 0

    # Тестовые чтения
    readings = [
        {
            "reading_id": str(uuid.uuid4()),
            "telegram_id": 123456789,
            "type": "daily",
            "question": None,
            "cards": [{"card_id": "major-0", "position": "daily"}],
            "interpretation": "Ваша карта дня: Шут\n\nНачало пути, спонтанность, невинность, потенциал\n\nКлючевые аспекты на сегодня:\n• Открытость новому\n• Спонтанность\n• Безусловное принятие",
            "created_at": "2025-04-15T10:15:00",
        },
        {
            "reading_id": str(uuid.uuid4()),
            "telegram_id": 123456789,
            "type": "three_card",
            "question": "Что ждет меня в карьере в ближайшие месяцы?",
            "cards": [
                {"card_id": "wands-7", "position": "past"},
                {"card_id": "pentacles-8", "position": "present"},
                {"card_id": "cups-9", "position": "future"}
            ],
            "interpretation": "Расклад на три карты: Что ждет меня в карьере в ближайшие месяцы?\n\nПрошлое: 7 Жезлов\nВы преодолевали препятствия и защищали свою позицию.\n\nНастоящее: 8 Пентаклей\nСейчас вы усердно работаете, совершенствуя свои навыки.\n\nБудущее: 9 Чаш\nВас ждет эмоциональное удовлетворение и исполнение желаний в карьере.",
            "created_at": "2025-04-14T14:30:00",
        },
        {
            "reading_id": str(uuid.uuid4()),
            "telegram_id": 987654321,
            "type": "daily",
            "question": None,
            "cards": [{"card_id": "major-1", "position": "daily"}],
            "interpretation": "Ваша карта дня: Маг\n\nМастерство, манипуляция энергиями, сознательное творчество\n\nКлючевые аспекты на сегодня:\n• Проявление воли\n• Мастерство\n• Творческий потенциал",
            "created_at": "2025-04-15T09:20:00",
        },
        {
            "reading_id": str(uuid.uuid4()),
            "telegram_id": 987654321,
            "type": "celtic_cross",
            "question": "Как мне улучшить отношения с партнером?",
            "cards": [
                {"card_id": "cups-2", "position": "center"},
                {"card_id": "swords-5", "position": "crossing"},
                {"card_id": "pentacles-4", "position": "below"},
                {"card_id": "cups-6", "position": "behind"},
                {"card_id": "cups-ace", "position": "above"},
                {"card_id": "major-6", "position": "before"},
                {"card_id": "major-14", "position": "self"},
                {"card_id": "wands-queen", "position": "environment"},
                {"card_id": "swords-9", "position": "hopes_fears"},
                {"card_id": "major-19", "position": "outcome"}
            ],
            "interpretation": "Подробная интерпретация кельтского креста по вопросу об улучшении отношений...",
            "created_at": "2025-04-13T16:45:00",
        }
    ]

    # Загружаем чтения в таблицу
    count = 0
    for reading in readings:
        try:
            table.put_item(Item=reading)
            count += 1
            logger.info(f"Загружено чтение: {reading['type']} для пользователя {reading['telegram_id']}")
        except Exception as e:
            logger.error(f"Ошибка при загрузке чтения {reading['reading_id']}: {e}")

    logger.info(f"Загружено {count} тестовых чтений в таблицу {table_name}")
    return count


def load_test_payments():
    """
    Загружает тестовые платежи в таблицу Payments.
    
    Returns:
        int: Количество загруженных платежей
    """
    table_name = f'{DYNAMODB_TABLE_PREFIX}Payments'
    dynamodb = get_dynamodb_resource()
    table = dynamodb.Table(table_name)

    # Проверяем, есть ли уже платежи в таблице
    try:
        response = table.scan(Select='COUNT')
        count = response.get('Count', 0)

        if count > 0:
            logger.info(f"В таблице {table_name} уже есть {count} платежей")
            return count
    except Exception as e:
        logger.error(f"Ошибка при проверке таблицы {table_name}: {e}")
        return 0

    # Тестовые платежи
    payments = [
        {
            "payment_id": str(uuid.uuid4()),
            "telegram_id": 987654321,
            "stripe_payment_id": "pi_3OxabcDefGhiJklm1234567890",
            "amount": 19900,
            "currency": "rub",
            "status": "paid",
            "product_id": "daily_enhanced",
            "product_name": "Расширенное толкование карты дня",
            "reading_id": None,
            "created_at": "2025-04-15T10:30:00",
            "updated_at": "2025-04-15T10:32:00",
        },
        {
            "payment_id": str(uuid.uuid4()),
            "telegram_id": 987654321,
            "stripe_payment_id": "pi_3OxdefGhiJklmNopq1234567890",
            "amount": 49900,
            "currency": "rub",
            "status": "paid",
            "product_id": "complex_reading",
            "product_name": "Комплексный расклад",
            "reading_id": None,
            "created_at": "2025-04-14T15:20:00",
            "updated_at": "2025-04-14T15:25:00",
        }
    ]

    # Загружаем платежи в таблицу
    count = 0
    for payment in payments:
        try:
            table.put_item(Item=payment)
            count += 1
            logger.info(f"Загружен платеж: {payment['product_name']} для пользователя {payment['telegram_id']}")
        except Exception as e:
            logger.error(f"Ошибка при загрузке платежа {payment['payment_id']}: {e}")

    logger.info(f"Загружено {count} тестовых платежей в таблицу {table_name}")
    return count


def main():
    """Основная функция скрипта."""
    logger.info("Начало инициализации таблиц DynamoDB")

    try:
        # Создаем таблицы
        created_tables = create_tables()
        logger.info(f"Создано {len(created_tables)} таблиц")

        # Ждем, пока таблицы станут активными
        if created_tables:
            logger.info("Ожидание активации таблиц...")
            time.sleep(5)

        # Загружаем данные
        cards_count = load_tarot_cards()
        texts_count = load_bot_texts()
        buttons_count = load_buttons()
        prompts_count = load_openai_prompts()
        users_count = load_test_users()
        readings_count = load_test_readings()
        payments_count = load_test_payments()

        # Выводим статистику
        logger.info("Инициализация таблиц DynamoDB завершена")
        logger.info(f"Загружено карт Таро: {cards_count}")
        logger.info(f"Загружено текстов бота: {texts_count}")
        logger.info(f"Загружено кнопок: {buttons_count}")
        logger.info(f"Загружено промптов OpenAI: {prompts_count}")
        logger.info(f"Загружено тестовых пользователей: {users_count}")
        logger.info(f"Загружено тестовых чтений: {readings_count}")
        logger.info(f"Загружено тестовых платежей: {payments_count}")
    except Exception as e:
        logger.error(f"Ошибка при инициализации таблиц DynamoDB: {e}", exc_info=True)


if __name__ == '__main__':
    main()
