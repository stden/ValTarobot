#!/usr/bin/env python3
"""
Скрипт для загрузки карт Таро в базу данных.
"""
import logging
from datetime import datetime

# Настройка логирования
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Импортируем модели
try:
    from dynamo_models import CardModel, init_dynamodb
    logger.info("Успешно импортированы модели из dynamo_models")
except ImportError as e:
    logger.error(f"Ошибка при импорте моделей из dynamo_models: {e}")
    exit(1)

def get_tarot_cards_data():
    """
    Возвращает данные карт Таро для загрузки в базу данных.
    
    Returns:
        list: Список словарей с данными карт
    """
    # Старшие арканы
    major_arcana = [
        {
            "id": 1,
            "name": "Шут",
            "description": "Карта новых начинаний и свободного духа.",
            "upright_meaning": "Новые начинания, приключения, спонтанность, потенциал.",
            "reversed_meaning": "Безрассудство, необдуманные решения, наивность, риск."
        },
        {
            "id": 2,
            "name": "Маг",
            "description": "Карта силы воли, инициативы и мастерства.",
            "upright_meaning": "Сила воли, мастерство, инициатива, концентрация.",
            "reversed_meaning": "Обман, хитрость, нерешительность, отсутствие планирования."
        },
        {
            "id": 3,
            "name": "Верховная Жрица",
            "description": "Карта интуиции, тайных знаний и мудрости.",
            "upright_meaning": "Интуиция, мудрость, тайные знания, внутренний голос.",
            "reversed_meaning": "Скрытые мотивы, поверхностность, непонимание знаков."
        },
        {
            "id": 4,
            "name": "Императрица",
            "description": "Карта изобилия, творческой энергии и заботы.",
            "upright_meaning": "Изобилие, плодородие, материнство, творчество.",
            "reversed_meaning": "Блокировка творчества, зависимость, чрезмерная забота."
        },
        {
            "id": 5,
            "name": "Император",
            "description": "Карта власти, лидерства и стабильности.",
            "upright_meaning": "Власть, авторитет, структура, контроль, защита.",
            "reversed_meaning": "Доминирование, чрезмерный контроль, негибкость."
        },
        {
            "id": 6,
            "name": "Иерофант",
            "description": "Карта духовного наставничества и традиций.",
            "upright_meaning": "Духовное наставничество, традиции, обучение, вера.",
            "reversed_meaning": "Догматизм, чрезмерное следование правилам, бунт."
        },
        {
            "id": 7,
            "name": "Влюбленные",
            "description": "Карта любви, выбора и гармонии.",
            "upright_meaning": "Любовь, партнерство, важный выбор, гармония.",
            "reversed_meaning": "Неверный выбор, дисгармония, дисбаланс в отношениях."
        },
        {
            "id": 8,
            "name": "Колесница",
            "description": "Карта победы, контроля и целеустремленности.",
            "upright_meaning": "Победа, контроль, сила воли, целеустремленность.",
            "reversed_meaning": "Потеря контроля, агрессия, отсутствие направления."
        },
        {
            "id": 9,
            "name": "Сила",
            "description": "Карта внутренней силы, мужества и сострадания.",
            "upright_meaning": "Внутренняя сила, мужество, сострадание, влияние.",
            "reversed_meaning": "Слабость, неуверенность, недостаток сострадания."
        },
        {
            "id": 10,
            "name": "Отшельник",
            "description": "Карта самоанализа, внутреннего поиска и мудрости.",
            "upright_meaning": "Самоанализ, поиск истины, внутренняя мудрость.",
            "reversed_meaning": "Изоляция, одиночество, нежелание слушать советы."
        },
        {
            "id": 11,
            "name": "Колесо Фортуны",
            "description": "Карта судьбы, перемен и новых возможностей.",
            "upright_meaning": "Судьба, удача, перемены, поворотный момент.",
            "reversed_meaning": "Неудача, неблагоприятный поворот событий, сопротивление изменениям."
        },
        {
            "id": 12,
            "name": "Справедливость",
            "description": "Карта правосудия, равновесия и честности.",
            "upright_meaning": "Справедливость, правосудие, истина, баланс.",
            "reversed_meaning": "Несправедливость, нечестность, дисбаланс, предвзятость."
        },
        {
            "id": 13,
            "name": "Повешенный",
            "description": "Карта жертвенности, нового видения и паузы.",
            "upright_meaning": "Жертвенность, новая перспектива, пауза, отказ.",
            "reversed_meaning": "Нежелание жертвовать, промедление, сопротивление."
        },
        {
            "id": 14,
            "name": "Смерть",
            "description": "Карта трансформации, окончания и нового начала.",
            "upright_meaning": "Трансформация, окончание, изменение, переход.",
            "reversed_meaning": "Сопротивление изменениям, застой, упущенный переход."
        },
        {
            "id": 15,
            "name": "Умеренность",
            "description": "Карта гармонии, баланса и терпения.",
            "upright_meaning": "Баланс, гармония, терпение, умеренность.",
            "reversed_meaning": "Дисбаланс, чрезмерность, нетерпение, конфликт."
        },
        {
            "id": 16,
            "name": "Дьявол",
            "description": "Карта искушения, привязанности и материализма.",
            "upright_meaning": "Привязанность, зависимость, материализм, искушение.",
            "reversed_meaning": "Освобождение, преодоление зависимости, раскрытие иллюзий."
        },
        {
            "id": 17,
            "name": "Башня",
            "description": "Карта внезапных изменений, откровений и освобождения.",
            "upright_meaning": "Внезапные изменения, откровение, потрясение, освобождение.",
            "reversed_meaning": "Избегание потрясений, продолжающийся кризис, боязнь перемен."
        },
        {
            "id": 18,
            "name": "Звезда",
            "description": "Карта надежды, вдохновения и душевного спокойствия.",
            "upright_meaning": "Надежда, вдохновение, духовность, обновление.",
            "reversed_meaning": "Утрата надежды, разочарование, пессимизм, отсутствие веры."
        },
        {
            "id": 19,
            "name": "Луна",
            "description": "Карта иллюзий, интуиции и подсознания.",
            "upright_meaning": "Иллюзии, интуиция, подсознание, тайны, сны.",
            "reversed_meaning": "Замешательство, страх, обман, скрытые враги."
        },
        {
            "id": 20,
            "name": "Солнце",
            "description": "Карта радости, успеха и жизненной энергии.",
            "upright_meaning": "Радость, успех, изобилие, энергия, позитив.",
            "reversed_meaning": "Временная радость, депрессия, недостаток ясности."
        },
        {
            "id": 21,
            "name": "Суд",
            "description": "Карта возрождения, самоанализа и обновления.",
            "upright_meaning": "Возрождение, обновление, пробуждение, призвание.",
            "reversed_meaning": "Сомнение, избегание призыва, сожаление, нерешительность."
        },
        {
            "id": 22,
            "name": "Мир",
            "description": "Карта завершения, целостности и достижения.",
            "upright_meaning": "Завершение, достижение, путешествие, гармония.",
            "reversed_meaning": "Незавершенность, спешка, отсутствие закрытия."
        }
    ]
    
    # Расширяем каждую карту дополнительной информацией
    for card in major_arcana:
        card["image_url"] = f"https://example.com/tarot/cards/{card['id']}.jpg"
        card["created_at"] = datetime.now().isoformat()
    
    return major_arcana

def fix_cards():
    """
    Загружает карты Таро в базу данных.
    """
    logger.info("Начало загрузки карт Таро в базу данных")
    
    # Получаем данные карт
    cards_data = get_tarot_cards_data()
    logger.info(f"Подготовлено {len(cards_data)} карт для загрузки")
    
    # Проверяем, существует ли таблица CardModel
    if not CardModel.exists():
        logger.info("Таблица CardModel не существует, создаем...")
        try:
            init_dynamodb()
            logger.info("Таблица CardModel успешно создана")
        except Exception as e:
            logger.error(f"Ошибка при создании таблицы CardModel: {e}")
            return False
    
    # Проверяем, есть ли уже карты в таблице
    try:
        card_exists = False
        for _ in CardModel.scan(limit=1):
            card_exists = True
            break
        
        if card_exists:
            logger.info("В таблице уже есть карты Таро, удаляем их перед загрузкой новых...")
            try:
                # Удаляем существующие карты
                for card in CardModel.scan():
                    card.delete()
                logger.info("Существующие карты удалены")
            except Exception as e:
                logger.error(f"Ошибка при удалении существующих карт: {e}")
    except Exception as e:
        logger.error(f"Ошибка при проверке существующих карт: {e}")
    
    # Загружаем карты в базу данных
    success_count = 0
    for card_data in cards_data:
        try:
            card = CardModel(
                id=card_data["id"],
                name=card_data["name"],
                description=card_data["description"],
                upright_meaning=card_data["upright_meaning"],
                reversed_meaning=card_data["reversed_meaning"],
                image_url=card_data["image_url"],
                created_at=datetime.now()
            )
            card.save()
            success_count += 1
            logger.info(f"Загружена карта: {card_data['name']} (ID: {card_data['id']})")
        except Exception as e:
            logger.error(f"Ошибка при загрузке карты {card_data['name']}: {e}")
    
    logger.info(f"Загрузка карт Таро завершена. Загружено {success_count} из {len(cards_data)} карт")
    return success_count > 0

if __name__ == "__main__":
    fix_cards()