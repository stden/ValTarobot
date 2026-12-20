"""
Card model for DynamoDB.

This module contains the CardModel and CardMap classes for Tarot cards.
"""
from datetime import datetime

from models.base import (
    DYNAMODB_HOST,
    REGION,
    TABLE_PREFIX,
    BooleanAttribute,
    MapAttribute,
    Model,
    NumberAttribute,
    UnicodeAttribute,
    UTCDateTimeAttribute,
    logger,
)


class CardMap(MapAttribute):
    """Вспомогательный класс для карт в чтениях."""
    card_id = NumberAttribute()
    name = UnicodeAttribute()
    position = UnicodeAttribute()
    is_reversed = BooleanAttribute(default=False)


class CardModel(Model):
    """Модель для карт Таро."""

    class Meta:
        table_name = f"{TABLE_PREFIX}Cards"
        region = REGION
        host = DYNAMODB_HOST
        create_table = False  # Отключаем автоматическое создание таблицы

    key = UnicodeAttribute(hash_key=True)
    name = UnicodeAttribute()
    description = UnicodeAttribute()
    upright_meaning = UnicodeAttribute()
    reversed_meaning = UnicodeAttribute()
    image_url = UnicodeAttribute(null=True)
    created_at = UTCDateTimeAttribute(default=datetime.now)

    @classmethod
    def get_card_by_key(cls, card_key: str) -> 'CardModel':
        """Получить карту по ключу."""
        try:
            return cls.get(card_key)
        except cls.DoesNotExist:
            logger.error(f"Карта с ключом {card_key} не найдена")
            return None
        except Exception as e:
            logger.error(f"Ошибка при получении карты {card_key}: {e}")
            return None

    @classmethod
    def get_card_by_id(cls, card_id: int) -> 'CardModel':
        """Получить карту по ID (устаревший метод, используйте get_card_by_key)."""
        try:
            # Преобразуем ID в строку для поиска по ключу
            return cls.get(str(card_id))
        except cls.DoesNotExist:
            logger.error(f"Карта с ID {card_id} не найдена")
            return None
        except Exception as e:
            logger.error(f"Ошибка при получении карты {card_id}: {e}")
            return None
