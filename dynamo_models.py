"""
Модели для работы с DynamoDB.

Этот модуль содержит модели для работы с DynamoDB, используя библиотеку PynamoDB.
Для улучшения организации кода, модели были перемещены в отдельные файлы в пакете models.
Этот файл обеспечивает обратную совместимость с существующим кодом.
"""
from datetime import datetime, timedelta, timezone
import uuid
from typing import List, Dict, Any, Optional

# Импортируем все модели из пакета models
from models.card_model import CardModel, CardMap
from models.user_model import UserModel
from models.reading_model import ReadingModel
from models.bot_text_model import BotTextModel
from models.button_model import ButtonModel
from models.openai_prompt_model import OpenAIPromptModel
from models.user_message_model import UserMessageModel
# from models.payment_model import PaymentModel  # Removed - no longer using payments

# Импортируем утилиты
from models.utils import create_tables

# Импортируем константы из base для обратной совместимости
from models.base import REGION, TABLE_PREFIX, DYNAMODB_HOST, logger

# Импортируем менеджер базы данных
from db import DynamoDBManager

# Импортируем необходимые атрибуты для обратной совместимости
from pynamodb.attributes import MapAttribute, NumberAttribute, UnicodeAttribute, BooleanAttribute, UTCDateTimeAttribute, \
    ListAttribute
from pynamodb.models import Model

from logging_utils import log_tg


# CardMap и CardModel импортированы из models/card_model.py


# UserModel импортирована из models/user_model.py


# ReadingModel импортирована из models/reading_model.py


# BotTextModel импортирована из models/bot_text_model.py


class ButtonModel(Model):
    """Model for storing Telegram bot buttons."""

    class Meta:
        table_name = f"{TABLE_PREFIX}Buttons"
        region = REGION
        host = DYNAMODB_HOST
        create_table = False  # Disable automatic table creation

    button_id = UnicodeAttribute(hash_key=True)  # Unique button identifier
    text = UnicodeAttribute()  # Text displayed on the button
    url = UnicodeAttribute(null=True)  # URL for InlineKeyboardButton with web link
    category = UnicodeAttribute(default="default")  # Button category for grouping
    description = UnicodeAttribute(null=True)  # Description of the button's purpose
    is_visible = BooleanAttribute(default=True)  # Button visibility flag
    created_at = UTCDateTimeAttribute(default=datetime.now)
    updated_at = UTCDateTimeAttribute(default=datetime.now)

    @classmethod
    def get_button(cls, button_id: str) -> Optional['ButtonModel']:
        """
        Get a button by ID.

        Args:
            button_id: The button's unique identifier

        Returns:
            Optional[ButtonModel]: The button object or None if not found
        """
        try:
            return cls.get(button_id)
        except cls.DoesNotExist:
            logger.warning(f"Button with ID '{button_id}' not found")
            return None
        except Exception as e:
            logger.error(f"Error retrieving button '{button_id}': {e}")
            return None

    @classmethod
    def get_button_text(cls, button_id: str) -> str:
        """
        Get button text by ID.

        Args:
            button_id: The button's unique identifier

        Returns:
            str: The button text or an error message if not found
        """
        try:
            button = cls.get(button_id)
            return button.text
        except cls.DoesNotExist:
            logger.warning(f"Button with ID '{button_id}' not found")
            return f"Button not found: {button_id}"
        except Exception as e:
            logger.error(f"Error retrieving button text '{button_id}': {e}")
            return f"Error: {button_id}"

    @classmethod
    def get_buttons_by_category(cls, category: str, only_visible: bool = False) -> List['ButtonModel']:
        """
        Get all buttons from the specified category.

        Args:
            category: Button category
            only_visible: If True, returns only visible buttons

        Returns:
            List[ButtonModel]: List of button objects
        """
        try:
            filter_condition = cls.category == category
            if only_visible:
                filter_condition = filter_condition & cls.is_visible

            return list(cls.scan(filter_condition=filter_condition))
        except Exception as e:
            logger.error(f"Error retrieving buttons for category '{category}': {e}")
            return []

    @classmethod
    def _button_to_dict(cls, button: 'ButtonModel') -> Dict[str, Any]:
        """
        Convert a button model to a dictionary.

        Args:
            button: The button model to convert

        Returns:
            Dict[str, Any]: Dictionary representation of the button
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
    def get_visible_buttons(cls) -> List[Dict[str, Any]]:
        """
        Get only visible buttons.

        Returns:
            List[Dict[str, Any]]: List of dictionaries with visible button data
        """
        try:
            all_buttons = []
            for button in cls.scan(filter_condition=cls.is_visible):
                all_buttons.append(cls._button_to_dict(button))
            return all_buttons
        except Exception as e:
            logger.error(f"Error retrieving visible buttons: {e}")
            return []

    @classmethod
    def get_all_buttons(cls) -> List[Dict[str, Any]]:
        """
        Get all buttons.

        Returns:
            List[Dict[str, Any]]: List of dictionaries with all button data
        """
        try:
            all_buttons = []
            for button in cls.scan():
                all_buttons.append(cls._button_to_dict(button))
            return all_buttons
        except Exception as e:
            logger.error(f"Error retrieving all buttons: {e}")
            return []

    @classmethod
    def update_button(cls, button_id: str, **kwargs) -> bool:
        """
        Update a button.

        Args:
            button_id: Button ID
            **kwargs: Fields to update

        Returns:
            bool: True if update was successful, False otherwise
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
            logger.warning(f"Button with ID '{button_id}' not found during update")
            return False
        except Exception as e:
            logger.error(f"Error updating button '{button_id}': {e}")
            return False

    @classmethod
    def create_button(cls, button_id: str, text: str,
                      url: str = None, category: str = "default",
                      description: str = None, is_visible: bool = True) -> Optional['ButtonModel']:
        """
        Create a new button.

        Args:
            button_id: Unique button identifier
            text: Button text
            url: Optional URL for web links
            category: Button category (default: "default")
            description: Optional button description
            is_visible: Button visibility flag (default: True)

        Returns:
            Optional[ButtonModel]: The created button or None if creation failed
        """
        try:
            button = cls(
                button_id=button_id,
                text=text,
                url=url,
                category=category,
                description=description,
                is_visible=is_visible,
                created_at=datetime.now(),
                updated_at=datetime.now()
            )
            button.save()
            return button
        except Exception as e:
            logger.error(f"Error creating button '{button_id}': {e}")
            return None


class OpenAIPromptModel(Model):
    """Модель для хранения промптов OpenAI."""

    class Meta:
        table_name = f"{TABLE_PREFIX}OpenAIPrompts"
        region = REGION
        host = DYNAMODB_HOST
        create_table = False  # Отключаем автоматическое создание таблицы

    prompt_id = UnicodeAttribute(hash_key=True)
    system_prompt = UnicodeAttribute(null=True)
    user_prompt_template = UnicodeAttribute()
    description = UnicodeAttribute(null=True)
    max_tokens = NumberAttribute(default=500)
    temperature = NumberAttribute(default=0.7)
    created_at = UTCDateTimeAttribute(default=datetime.now)
    updated_at = UTCDateTimeAttribute(default=datetime.now)

    @classmethod
    def get_prompt(cls, prompt_id: str) -> Optional[Dict[str, Any]]:
        """Получить промпт по ID."""
        try:
            prompt = cls.get(prompt_id)
            return {
                'prompt_id': prompt.prompt_id,
                'system_prompt': prompt.system_prompt,
                'user_prompt_template': prompt.user_prompt_template,
                'max_tokens': prompt.max_tokens,
                'temperature': prompt.temperature
            }
        except cls.DoesNotExist:
            logger.warning(f"Промпт с ID '{prompt_id}' не найден")
            return None
        except Exception as e:
            logger.error(f"Ошибка при получении промпта '{prompt_id}': {e}")
            return None

    @classmethod
    def get_all_prompts(cls) -> List[Dict[str, Any]]:
        """Получить все промпты."""
        try:
            all_prompts = []
            for prompt in cls.scan():
                all_prompts.append({
                    'prompt_id': prompt.prompt_id,
                    'system_prompt': prompt.system_prompt,
                    'user_prompt_template': prompt.user_prompt_template,
                    'description': prompt.description,
                    'max_tokens': prompt.max_tokens,
                    'temperature': prompt.temperature
                })
            return all_prompts
        except Exception as e:
            logger.error(f"Ошибка при получении всех промптов: {e}")
            return []

    @classmethod
    def update_prompt(cls, prompt_id: str, **kwargs) -> bool:
        """Обновить промпт."""
        try:
            prompt = cls.get(prompt_id)

            # Обновляем все переданные поля
            for key, value in kwargs.items():
                if hasattr(prompt, key):
                    setattr(prompt, key, value)

            # Обновляем дату изменения
            prompt.updated_at = datetime.now()
            prompt.save()
            return True
        except cls.DoesNotExist:
            logger.warning(f"Промпт с ID '{prompt_id}' не найден при обновлении")
            return False
        except Exception as e:
            logger.error(f"Ошибка при обновлении промпта '{prompt_id}': {e}")
            return False

    @classmethod
    def create_prompt(cls, prompt_id: str, user_prompt_template: str,
                      system_prompt: str = None, description: str = None,
                      max_tokens: int = 500, temperature: float = 0.7) -> 'OpenAIPromptModel':
        """Создать новый промпт."""
        try:
            prompt = cls(
                prompt_id=prompt_id,
                system_prompt=system_prompt,
                user_prompt_template=user_prompt_template,
                description=description,
                max_tokens=max_tokens,
                temperature=temperature,
                created_at=datetime.now(),
                updated_at=datetime.now()
            )
            prompt.save()
            return prompt
        except Exception as e:
            logger.error(f"Ошибка при создании промпта '{prompt_id}': {e}")
            return None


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
                          message_type: str = "text", additional_data: Dict[str, Any] = None) -> Optional[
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
                         message_type: str = "text", additional_data: Dict[str, Any] = None) -> Optional[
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


class PaymentModel(Model):
    """
    Модель для отслеживания платежей и подписок пользователей.

    Attributes:
        payment_id (str): Уникальный идентификатор платежа (хэш-ключ)
        telegram_id (int): ID пользователя в Telegram (диапазонный ключ)
        payment_type (str): Тип платежа ('single_reading', 'monthly_subscription', 'premium_reading')
        amount (float): Сумма платежа
        currency (str): Валюта платежа (rub, usd, и т.д.)
        status (str): Статус платежа ('pending', 'completed', 'failed', 'refunded')
        stripe_session_id (str): ID сессии платежа в Stripe
        created_at (datetime): Дата и время создания платежа
        completed_at (datetime): Дата и время выполнения платежа
        valid_until (datetime): Дата и время, до которого действительна подписка
        is_subscription (bool): True, если это повторяющийся платеж по подписке
        metadata (dict): Дополнительные данные о платеже
    """

    class Meta:
        table_name = f"{TABLE_PREFIX}Payments"
        region = REGION
        host = DYNAMODB_HOST
        create_table = False  # Отключаем автоматическое создание таблицы

    payment_id = UnicodeAttribute(hash_key=True)
    telegram_id = NumberAttribute(range_key=True)
    payment_type = UnicodeAttribute()
    amount = NumberAttribute()
    currency = UnicodeAttribute()
    status = UnicodeAttribute()
    stripe_session_id = UnicodeAttribute(null=True)
    created_at = UTCDateTimeAttribute(default=datetime.now)
    completed_at = UTCDateTimeAttribute(null=True)
    valid_until = UTCDateTimeAttribute(null=True)
    is_subscription = BooleanAttribute(default=False)
    metadata = MapAttribute(null=True)

    @classmethod
    def create_payment(cls, telegram_id: int, payment_type: str, amount: float,
                       currency: str = "rub", stripe_session_id: str = None,
                       is_subscription: bool = False, metadata: dict = None) -> Optional['PaymentModel']:
        """
        Создает новую запись о платеже.

        Args:
            telegram_id: ID пользователя в Telegram
            payment_type: Тип платежа ('single_reading', 'monthly_subscription', 'premium_reading')
            amount: Сумма платежа
            currency: Валюта платежа (rub, usd, и т.д.)
            stripe_session_id: ID сессии платежа в Stripe
            is_subscription: True, если это повторяющийся платеж по подписке
            metadata: Дополнительные данные о платеже

        Returns:
            PaymentModel: Созданная модель платежа или None в случае ошибки
        """
        try:
            # Создаем уникальный ID платежа на основе времени и ID пользователя
            import random
            now = datetime.now()
            payment_id = f"pay_{now.strftime('%Y%m%d%H%M%S')}_{telegram_id}_{random.randint(1000, 9999)}"

            # Определяем срок действия для подписок
            valid_until = None
            if is_subscription and payment_type == "monthly_subscription":
                valid_until = now + timedelta(days=30)

            payment = cls(
                payment_id=payment_id,
                telegram_id=telegram_id,
                payment_type=payment_type,
                amount=amount,
                currency=currency,
                status="pending",
                stripe_session_id=stripe_session_id,
                created_at=now,
                completed_at=None,
                valid_until=valid_until,
                is_subscription=is_subscription,
                metadata=metadata
            )
            payment.save()
            logger.info(f"Платеж {payment_id} успешно создан для пользователя {telegram_id}")
            return payment
        except Exception as e:
            logger.error(f"Ошибка при создании платежа: {e}")
            return None

    @classmethod
    def update_payment_status(cls, payment_id: str, status: str,
                              completed_at: datetime = None) -> bool:
        """
        Обновляет статус платежа.

        Args:
            payment_id: ID платежа
            status: Новый статус ('pending', 'completed', 'failed', 'refunded')
            completed_at: Дата и время выполнения платежа

        Returns:
            bool: True если статус обновлен успешно, иначе False
        """
        try:
            payment = cls.get(payment_id)
            payment.status = status

            if status == "completed" and not payment.completed_at:
                payment.completed_at = completed_at or datetime.now()

            payment.save()
            logger.info(f"Статус платежа {payment_id} обновлен на {status}")
            return True
        except Exception as e:
            logger.error(f"Ошибка при обновлении статуса платежа {payment_id}: {e}")
            return False

    @classmethod
    def get_user_payments(cls, telegram_id: int, limit: int = 10,
                          status: str = None) -> List['PaymentModel']:
        """
        Получает платежи пользователя.

        Args:
            telegram_id: ID пользователя в Telegram
            limit: Максимальное количество платежей
            status: Статус платежей для фильтрации (опционально)

        Returns:
            List[PaymentModel]: Список моделей платежей
        """
        try:
            payments = []
            query = cls.query(
                telegram_id,
                scan_index_forward=False,  # Сначала новые платежи
                limit=limit
            )

            for payment in query:
                if status is None or payment.status == status:
                    payments.append(payment)

                    # Если достигли лимита, выходим
                    if len(payments) >= limit:
                        break

            return payments
        except Exception as e:
            logger.error(f"Ошибка при получении платежей пользователя {telegram_id}: {e}")
            return []

    @classmethod
    def check_subscription(cls, telegram_id: int, subscription_type: str = "monthly_subscription") -> bool:
        """
        Проверяет наличие активной подписки у пользователя.

        Args:
            telegram_id: ID пользователя в Telegram
            subscription_type: Тип подписки

        Returns:
            bool: True если у пользователя есть активная подписка, иначе False
        """
        try:
            # Ищем активные подписки пользователя
            query = cls.query(
                telegram_id,
                cls.payment_type == subscription_type,
                cls.status == "completed",
                cls.is_subscription == True,
                limit=1
            )

            now = datetime.now(timezone.utc)

            for payment in query:
                # Проверяем срок действия подписки
                if payment.valid_until and payment.valid_until > now:
                    return True

            return False
        except Exception as e:
            logger.error(f"Ошибка при проверке подписки пользователя {telegram_id}: {e}")
            return False


def create_tables():
    """Создать все таблицы, если они не существуют."""
    from models.utils import create_tables as utils_create_tables
    return utils_create_tables()


def populate_default_data():
    """Заполнить базу данных начальными данными."""
    from models.utils import populate_default_data as utils_populate_default_data
    return utils_populate_default_data()


def init_dynamodb():
    """Инициализировать DynamoDB."""
    from models.utils import init_dynamodb as utils_init_dynamodb
    return utils_init_dynamodb()


# Регистрируем все модели в менеджере базы данных
models_to_register = [
    CardModel,
    UserModel,
    ReadingModel,
    BotTextModel,
    ButtonModel,
    OpenAIPromptModel,
    UserMessageModel,
    PaymentModel
]

for model in models_to_register:
    DynamoDBManager.register_model(model)
