"""
User message model for DynamoDB.

This module contains the UserMessageModel class for user and bot messages.
"""
from datetime import datetime
from typing import Any, Optional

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


class UserMessageModel(Model):
    """
    Модель для хранения сообщений пользователей и ответов бота.

    Attributes:
        message_id (str): Уникальный идентификатор сообщения (хэш-ключ)
        telegram_id (int): ID пользователя в Telegram (диапазонный ключ)
        chat_id (int): ID чата в Telegram
        message_text (str): Текст сообщения
        message_type (str): Тип сообщения (text, command, file и т.д.)
        timestamp (datetime): Дата и время сообщения
        is_bot_message (bool): True, если это сообщение от бота
        response_to (str): ID сообщения, на которое это является ответом
    """

    class Meta:
        table_name = f"{TABLE_PREFIX}UserMessages"
        region = REGION
        host = DYNAMODB_HOST
        create_table = False  # Отключаем автоматическое создание таблицы

    message_id = UnicodeAttribute(hash_key=True)
    telegram_id = NumberAttribute()
    chat_id = NumberAttribute()
    message_text = UnicodeAttribute()
    message_type = UnicodeAttribute(default="text")  # text, command, callback
    timestamp = UTCDateTimeAttribute(default=datetime.now)
    is_bot_message = BooleanAttribute(default=False)
    response_to = UnicodeAttribute(null=True)
    additional_data = MapAttribute(null=True)

    @classmethod
    def save_user_message(cls, telegram_id: int, chat_id: int, message_text: str,
                          message_type: str = "text", additional_data: dict[str, Any] = None) -> Optional[
        'UserMessageModel']:
        """
        Сохраняет сообщение пользователя.

        Args:
            telegram_id: ID пользователя в Telegram
            chat_id: ID чата
            message_text: Текст сообщения
            message_type: Тип сообщения (text, command, callback)
            additional_data: Дополнительные данные

        Returns:
            UserMessageModel: Сохраненное сообщение или None в случае ошибки
        """
        try:
            message_id = f"user_{telegram_id}_{int(datetime.now().timestamp())}"
            message = cls(
                message_id=message_id,
                telegram_id=telegram_id,
                chat_id=chat_id,
                message_text=message_text,
                message_type=message_type,
                timestamp=datetime.now(),
                is_bot_message=False,
                additional_data=additional_data
            )
            message.save()
            return message
        except Exception as e:
            logger.error(f"Ошибка при сохранении сообщения пользователя {telegram_id}: {e}")
            return None

    @classmethod
    def save_bot_message(cls, telegram_id: int, chat_id: int, message_text: str,
                         message_type: str = "text", additional_data: dict[str, Any] = None) -> Optional[
        'UserMessageModel']:
        """
        Сохраняет сообщение бота.

        Args:
            telegram_id: ID пользователя-получателя в Telegram
            chat_id: ID чата
            message_text: Текст сообщения
            message_type: Тип сообщения (text, command, callback)
            additional_data: Дополнительные данные

        Returns:
            UserMessageModel: Сохраненное сообщение или None в случае ошибки
        """
        try:
            message_id = f"bot_{telegram_id}_{int(datetime.now().timestamp())}"
            message = cls(
                message_id=message_id,
                telegram_id=telegram_id,
                chat_id=chat_id,
                message_text=message_text,
                message_type=message_type,
                timestamp=datetime.now(),
                is_bot_message=True,
                additional_data=additional_data
            )
            message.save()
            return message
        except Exception as e:
            logger.error(f"Ошибка при сохранении сообщения бота для пользователя {telegram_id}: {e}")
            return None
