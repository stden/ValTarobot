"""
Reading model for DynamoDB.

This module contains the ReadingModel class for Tarot readings.
"""
import uuid
from datetime import datetime

from models.base import (
    DYNAMODB_HOST,
    REGION,
    TABLE_PREFIX,
    ListAttribute,
    Model,
    NumberAttribute,
    UnicodeAttribute,
    UTCDateTimeAttribute,
    logger,
)
from models.card_model import CardMap


class ReadingModel(Model):
    """Модель для чтений Таро."""

    class Meta:
        table_name = f"{TABLE_PREFIX}Readings"
        region = REGION
        host = DYNAMODB_HOST
        create_table = False  # Отключаем автоматическое создание таблицы

    id = UnicodeAttribute(hash_key=True)
    telegram_id = NumberAttribute()
    layout_type = UnicodeAttribute()  # "single", "three", "celtic"
    timestamp = UTCDateTimeAttribute(default=datetime.now)
    question = UnicodeAttribute(null=True)
    cards = ListAttribute(of=CardMap)
    interpretation = UnicodeAttribute(null=True)

    @classmethod
    def create_reading(cls, telegram_id: int, layout_type: str, cards: list[dict], question: str = None,
                       interpretation: str = None) -> 'ReadingModel':
        """Создать запись о чтении."""
        try:
            # Создаем ID для чтения
            reading_id = str(uuid.uuid4())

            # Преобразуем карты из словарей в CardMap
            card_maps = []
            for card_data in cards:
                card_map = CardMap(
                    card_id=card_data['card_id'],
                    name=card_data['name'],
                    position=card_data['position'],
                    is_reversed=card_data.get('is_reversed', False)
                )
                card_maps.append(card_map)

            # Создаем запись о чтении
            reading = cls(
                id=reading_id,
                telegram_id=telegram_id,
                layout_type=layout_type,
                question=question,
                cards=card_maps,
                interpretation=interpretation
            )
            reading.save()
            return reading
        except Exception as e:
            logger.error(f"Ошибка при создании чтения: {e}")
            return None

    @classmethod
    def get_user_readings(cls, telegram_id: int, limit: int = 10) -> list['ReadingModel']:
        """Получить историю чтений пользователя."""
        try:
            # Используем scan с фильтром по telegram_id
            readings = list(cls.scan(
                filter_condition=(cls.telegram_id == telegram_id),
                limit=limit
            ))

            # Сортируем по времени, сначала новые
            readings.sort(key=lambda x: x.timestamp, reverse=True)
            return readings
        except Exception as e:
            logger.error(f"Ошибка при получении чтений пользователя {telegram_id}: {e}")
            return []
