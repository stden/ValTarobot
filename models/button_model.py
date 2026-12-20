"""
Модель кнопок для DynamoDB.

Этот модуль содержит класс ButtonModel для кнопок Telegram бота.
"""
from datetime import datetime
from typing import Any, Optional

from models.base import (
    DYNAMODB_HOST,
    REGION,
    TABLE_PREFIX,
    BooleanAttribute,
    Model,
    UnicodeAttribute,
    UTCDateTimeAttribute,
    logger,
)


class ButtonModel(Model):
    """Модель для хранения кнопок Telegram бота."""

    class Meta:
        table_name = f"{TABLE_PREFIX}Buttons"
        region = REGION
        host = DYNAMODB_HOST
        create_table = False  # Отключаем автоматическое создание таблицы

    button_id = UnicodeAttribute(hash_key=True)  # Уникальный идентификатор кнопки
    text = UnicodeAttribute()  # Текст, отображаемый на кнопке
    url = UnicodeAttribute(null=True)  # URL для InlineKeyboardButton с веб-ссылкой
    category = UnicodeAttribute(default="default")  # Категория кнопки для группировки
    description = UnicodeAttribute(null=True)  # Описание назначения кнопки
    is_visible = BooleanAttribute(default=True)  # Флаг видимости кнопки
    created_at = UTCDateTimeAttribute(default=datetime.now)
    updated_at = UTCDateTimeAttribute(default=datetime.now)

    @classmethod
    def get_button(cls, button_id: str) -> Optional['ButtonModel']:
        """
        Получить кнопку по ID.

        Args:
            button_id: Уникальный идентификатор кнопки

        Returns:
            Optional[ButtonModel]: Объект кнопки или None, если не найден
        """
        try:
            return cls.get(button_id)
        except cls.DoesNotExist:
            logger.warning(f"Кнопка с ID '{button_id}' не найдена")
            return None
        except Exception as e:
            logger.error(f"Ошибка при получении кнопки '{button_id}': {e}")
            return None

    @classmethod
    def get_button_text(cls, button_id: str) -> str:
        """
        Получить текст кнопки по ID.

        Args:
            button_id: Уникальный идентификатор кнопки

        Returns:
            str: Текст кнопки или сообщение об ошибке, если не найдено
        """
        try:
            button = cls.get(button_id)
            return button.text
        except cls.DoesNotExist:
            logger.warning(f"Кнопка с ID '{button_id}' не найдена")
            return f"Кнопка не найдена: {button_id}"
        except Exception as e:
            logger.error(f"Ошибка при получении текста кнопки '{button_id}': {e}")
            return f"Ошибка: {button_id}"

    @classmethod
    def get_buttons_by_category(cls, category: str, only_visible: bool = False) -> list['ButtonModel']:
        """
        Получить все кнопки из указанной категории.

        Args:
            category: Категория кнопок
            only_visible: Если True, возвращает только видимые кнопки

        Returns:
            List[ButtonModel]: Список объектов кнопок
        """
        try:
            filter_condition = cls.category == category
            if only_visible:
                filter_condition = filter_condition & cls.is_visible

            return list(cls.scan(filter_condition=filter_condition))
        except Exception as e:
            logger.error(f"Ошибка при получении кнопок для категории '{category}': {e}")
            return []

    @classmethod
    def _button_to_dict(cls, button: 'ButtonModel') -> dict[str, Any]:
        """
        Преобразовать модель кнопки в словарь.

        Args:
            button: Модель кнопки для преобразования

        Returns:
            Dict[str, Any]: Словарное представление кнопки
        """
        return {
            'button_id': button.button_id,
            'text': button.text,
            'url': button.url,
            'category': button.category,
            'description': button.description,
            'is_visible': button.is_visible
        }

    @classmethod
    def get_visible_buttons(cls) -> list[dict[str, Any]]:
        """
        Получить только видимые кнопки.

        Returns:
            List[Dict[str, Any]]: Список словарей с данными видимых кнопок
        """
        try:
            all_buttons = []
            for button in cls.scan(filter_condition=cls.is_visible):
                all_buttons.append(cls._button_to_dict(button))
            return all_buttons
        except Exception as e:
            logger.error(f"Ошибка при получении видимых кнопок: {e}")
            return []

    @classmethod
    def get_all_buttons(cls) -> list[dict[str, Any]]:
        """
        Получить все кнопки.

        Returns:
            List[Dict[str, Any]]: Список словарей со всеми данными кнопок
        """
        try:
            all_buttons = []
            for button in cls.scan():
                all_buttons.append(cls._button_to_dict(button))
            return all_buttons
        except Exception as e:
            logger.error(f"Ошибка при получении всех кнопок: {e}")
            return []

    @classmethod
    def update_button(cls, button_id: str, **kwargs) -> bool:
        """
        Обновить кнопку.

        Args:
            button_id: ID кнопки
            **kwargs: Поля для обновления

        Returns:
            bool: True, если обновление прошло успешно, иначе False
        """
        try:
            button = cls.get(button_id)
            for key, value in kwargs.items():
                if hasattr(button, key):
                    setattr(button, key, value)
            button.updated_at = datetime.now()
            button.save()
            return True
        except cls.DoesNotExist:
            logger.warning(f"Кнопка с ID '{button_id}' не найдена при обновлении")
            return False
        except Exception as e:
            logger.error(f"Ошибка при обновлении кнопки '{button_id}': {e}")
            return False

    @classmethod
    def create_button(cls, button_id: str, text: str, url: str = None,
                      category: str = "default", description: str = None, is_visible: bool = True) -> Optional['ButtonModel']:
        """
        Создать новую кнопку.

        Args:
            button_id: Уникальный идентификатор кнопки
            text: Текст кнопки
            url: Опциональный URL для веб-ссылок
            category: Категория кнопки (по умолчанию: "default")
            description: Опциональное описание кнопки
            is_visible: Флаг видимости кнопки (по умолчанию: True)

        Returns:
            Optional[ButtonModel]: Созданная кнопка или None, если создание не удалось
        """
        try:
            button = cls(
                button_id=button_id,
                text=text,
                url=url,
                category=category,
                description=description,
                is_visible=is_visible
            )
            button.save()
            return button
        except Exception as e:
            logger.error(f"Ошибка при создании кнопки '{button_id}': {e}")
            return None
