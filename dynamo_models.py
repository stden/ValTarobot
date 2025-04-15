"""
Модуль с моделями DynamoDB для Tarot Bot.
Используется PynamoDB для взаимодействия с AWS DynamoDB.
"""
import os
import uuid
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Union

from pynamodb.models import Model
from pynamodb.attributes import (
    UnicodeAttribute, NumberAttribute, UTCDateTimeAttribute, 
    BooleanAttribute, ListAttribute, MapAttribute
)

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Импортируем настройки из конфигурационного файла
from config import AWS_REGION, ENVIRONMENT, DYNAMODB_HOST, TABLE_PREFIX

# Настройки подключения к DynamoDB
REGION = AWS_REGION  # Северная Европа (Стокгольм)
ENVIRONMENT = ENVIRONMENT
HOST = DYNAMODB_HOST  # Для локальной разработки или тестирования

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
        host = HOST

    id = NumberAttribute(hash_key=True)
    name = UnicodeAttribute()
    description = UnicodeAttribute()
    upright_meaning = UnicodeAttribute()
    reversed_meaning = UnicodeAttribute()
    image_url = UnicodeAttribute(null=True)
    created_at = UTCDateTimeAttribute(default=datetime.now)

    @classmethod
    def get_card_by_id(cls, card_id: int) -> 'CardModel':
        """Получить карту по ID."""
        try:
            return cls.get(card_id)
        except cls.DoesNotExist:
            logger.error(f"Карта с ID {card_id} не найдена")
            return None
        except Exception as e:
            logger.error(f"Ошибка при получении карты {card_id}: {e}")
            return None

class UserModel(Model):
    """Модель для пользователей."""
    class Meta:
        table_name = f"{TABLE_PREFIX}Users"
        region = REGION
        host = HOST

    telegram_id = NumberAttribute(hash_key=True)
    username = UnicodeAttribute(null=True)
    first_name = UnicodeAttribute(null=True)
    last_name = UnicodeAttribute(null=True)
    created_at = UTCDateTimeAttribute(default=datetime.now)
    last_reading_date = UTCDateTimeAttribute(null=True)

    @property
    def can_read_daily(self) -> bool:
        """Проверка, может ли пользователь сделать ежедневное чтение."""
        if not self.last_reading_date:
            return True
        
        # Проверяем, был ли сегодня запрос
        # Обрабатываем случай, когда даты имеют разные форматы часовых поясов
        try:
            today = datetime.now().date()
            last_reading_date = self.last_reading_date.date()
            return today > last_reading_date
        except Exception as e:
            # Обработка ошибки сравнения дат с разными типами часовых поясов
            logger.error(f"Ошибка при сравнении дат: {e}")
            
            # Альтернативный способ проверки через timestamp
            now = datetime.now().timestamp()
            last_reading_timestamp = self.last_reading_date.timestamp()
            one_day_seconds = 24 * 60 * 60
            
            # Если прошло больше суток, то можно получить новую карту
            return (now - last_reading_timestamp) > one_day_seconds

    @classmethod
    def get_or_create(cls, telegram_id: int, **kwargs) -> 'UserModel':
        """Получить или создать пользователя."""
        try:
            return cls.get(telegram_id)
        except cls.DoesNotExist:
            user = cls(telegram_id=telegram_id, **kwargs)
            user.save()
            return user
        except Exception as e:
            logger.error(f"Ошибка при получении/создании пользователя {telegram_id}: {e}")
            return None

class ReadingModel(Model):
    """Модель для чтений Таро."""
    class Meta:
        table_name = f"{TABLE_PREFIX}Readings"
        region = REGION
        host = HOST

    id = UnicodeAttribute(hash_key=True)
    telegram_id = NumberAttribute()
    layout_type = UnicodeAttribute()  # "single", "three", "celtic"
    timestamp = UTCDateTimeAttribute(default=datetime.now)
    question = UnicodeAttribute(null=True)
    cards = ListAttribute(of=CardMap)
    interpretation = UnicodeAttribute(null=True)

    @classmethod
    def create_reading(cls, telegram_id: int, layout_type: str, cards: List[dict], question: str = None, interpretation: str = None) -> 'ReadingModel':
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
    def get_user_readings(cls, telegram_id: int, limit: int = 10) -> List['ReadingModel']:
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

class BotTextModel(Model):
    """Модель для текстов бота."""
    class Meta:
        table_name = f"{TABLE_PREFIX}BotTexts"
        region = REGION
        host = HOST

    key = UnicodeAttribute(hash_key=True)
    text = UnicodeAttribute()
    description = UnicodeAttribute(null=True)

    @classmethod
    def get_text(cls, key: str, **kwargs) -> str:
        """Получить текст по ключу и отформатировать его."""
        try:
            text_obj = cls.get(key)
            return text_obj.text.format(**kwargs) if kwargs else text_obj.text
        except cls.DoesNotExist:
            logger.warning(f"Текст с ключом '{key}' не найден")
            return f"Missing text: {key}"
        except KeyError as e:
            logger.error(f"Ошибка форматирования текста '{key}': отсутствует ключ {e}")
            return f"Format error in text: {key}"
        except Exception as e:
            logger.error(f"Ошибка при получении текста '{key}': {e}")
            return f"Error: {key}"

    @classmethod
    def get_all_texts(cls) -> Dict[str, str]:
        """Получить все тексты бота."""
        try:
            all_texts = {}
            for text in cls.scan():
                all_texts[text.key] = text.text
            return all_texts
        except Exception as e:
            logger.error(f"Ошибка при получении всех текстов: {e}")
            return {}

    @classmethod
    def update_text(cls, key: str, new_text: str) -> bool:
        """Обновить текст бота."""
        try:
            text_obj = cls.get(key)
            text_obj.text = new_text
            text_obj.save()
            return True
        except cls.DoesNotExist:
            logger.warning(f"Текст с ключом '{key}' не найден при обновлении")
            return False
        except Exception as e:
            logger.error(f"Ошибка при обновлении текста '{key}': {e}")
            return False

    @classmethod
    def create_text(cls, key: str, text: str, description: str = None) -> 'BotTextModel':
        """Создать новый текст бота."""
        try:
            text_obj = cls(
                key=key,
                text=text,
                description=description
            )
            text_obj.save()
            return text_obj
        except Exception as e:
            logger.error(f"Ошибка при создании текста '{key}': {e}")
            return None


class ButtonModel(Model):
    """Модель для хранения кнопок Telegram бота."""
    class Meta:
        table_name = "Tarot-Buttons"
        region = REGION
        host = HOST
        
    button_id = UnicodeAttribute(hash_key=True)  # Уникальный идентификатор кнопки
    text = UnicodeAttribute()  # Текст, отображаемый на кнопке
    callback_data = UnicodeAttribute(null=True)  # Данные обратного вызова для InlineKeyboardButton
    url = UnicodeAttribute(null=True)  # URL для InlineKeyboardButton с веб-ссылкой
    category = UnicodeAttribute(default="default")  # Категория кнопки для группировки
    description = UnicodeAttribute(null=True)  # Описание назначения кнопки
    is_visible = BooleanAttribute(default=True)  # Флаг видимости кнопки
    created_at = UTCDateTimeAttribute(default=datetime.now)
    updated_at = UTCDateTimeAttribute(default=datetime.now)
    
    @classmethod
    def get_button(cls, button_id: str) -> Optional['ButtonModel']:
        """Получить кнопку по ID."""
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
        """Получить текст кнопки по ID."""
        try:
            button = cls.get(button_id)
            return button.text
        except cls.DoesNotExist:
            logger.warning(f"Кнопка с ID '{button_id}' не найдена")
            return f"Button not found: {button_id}"
        except Exception as e:
            logger.error(f"Ошибка при получении текста кнопки '{button_id}': {e}")
            return f"Error: {button_id}"
    
    @classmethod
    def get_buttons_by_category(cls, category: str, only_visible: bool = False) -> List['ButtonModel']:
        """
        Получить все кнопки из указанной категории.
        
        Args:
            category: Категория кнопок
            only_visible: Если True, вернет только видимые кнопки
            
        Returns:
            List['ButtonModel']: Список кнопок
        """
        try:
            filter_condition = cls.category == category
            if only_visible:
                filter_condition = filter_condition & (cls.is_visible == True)
                
            return list(cls.scan(filter_condition=filter_condition))
        except Exception as e:
            logger.error(f"Ошибка при получении кнопок категории '{category}': {e}")
            return []
            
    @classmethod
    def get_visible_buttons(cls) -> List[Dict[str, Any]]:
        """
        Получить только видимые кнопки.
        
        Returns:
            List[Dict[str, Any]]: Список словарей с данными видимых кнопок
        """
        try:
            all_buttons = []
            for button in cls.scan(filter_condition=(cls.is_visible == True)):
                all_buttons.append({
                    'button_id': button.button_id,
                    'text': button.text,
                    'callback_data': button.callback_data,
                    'url': button.url,
                    'category': button.category,
                    'description': button.description,
                    'is_visible': button.is_visible
                })
            return all_buttons
        except Exception as e:
            logger.error(f"Ошибка при получении видимых кнопок: {e}")
            return []
    
    @classmethod
    def get_all_buttons(cls) -> List[Dict[str, Any]]:
        """Получить все кнопки."""
        try:
            all_buttons = []
            for button in cls.scan():
                all_buttons.append({
                    'button_id': button.button_id,
                    'text': button.text,
                    'callback_data': button.callback_data,
                    'url': button.url,
                    'category': button.category,
                    'description': button.description,
                    'is_visible': button.is_visible
                })
            return all_buttons
        except Exception as e:
            logger.error(f"Ошибка при получении всех кнопок: {e}")
            return []
    
    @classmethod
    def update_button(cls, button_id: str, **kwargs) -> bool:
        """Обновить кнопку."""
        try:
            button = cls.get(button_id)
            
            # Обновляем все переданные поля
            for key, value in kwargs.items():
                if hasattr(button, key):
                    setattr(button, key, value)
            
            # Обновляем дату изменения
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
    def create_button(cls, button_id: str, text: str, callback_data: str = None, 
                      url: str = None, category: str = "default", 
                      description: str = None, is_visible: bool = True) -> 'ButtonModel':
        """Создать новую кнопку."""
        try:
            button = cls(
                button_id=button_id,
                text=text,
                callback_data=callback_data,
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
            logger.error(f"Ошибка при создании кнопки '{button_id}': {e}")
            return None

class OpenAIPromptModel(Model):
    """Модель для хранения промптов OpenAI."""
    class Meta:
        table_name = f"{TABLE_PREFIX}OpenAIPrompts"
        region = REGION
        host = HOST
        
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

def create_tables():
    """Создать все таблицы, если они не существуют."""
    tables_created = 0
    
    # Создаем таблицы, если они не существуют
    for model in [CardModel, UserModel, ReadingModel, BotTextModel, OpenAIPromptModel, ButtonModel]:
        if not model.exists():
            model.create_table(read_capacity_units=5, write_capacity_units=5, wait=True)
            logger.info(f"Создана таблица {model.Meta.table_name}")
            tables_created += 1
    
    return tables_created

def populate_default_data():
    """Заполнить базу данных начальными данными."""
    try:
        # Импортируем здесь для избежания циклических импортов
        from dynamo_bot_texts import populate_bot_texts
        from dynamo_tarot_data import initialize_cards
        
        # Инициализируем карты Таро
        initialize_cards()
        
        # Инициализируем промпты OpenAI, если требуется
        # Для этого запустим скрипт миграции промптов
        try:
            import importlib.util
            spec = importlib.util.spec_from_file_location("migrate_openai_prompts", "migrate_openai_prompts.py")
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            module.migrate_prompts()
        except Exception as e:
            logger.warning(f"Не удалось загрузить промпты OpenAI: {e}")
        
        # Инициализируем тексты бота
        populate_bot_texts()
        
        # Инициализируем кнопки бота
        try:
            from dynamo_buttons import populate_buttons
            populate_buttons()
        except Exception as e:
            logger.warning(f"Не удалось загрузить кнопки бота: {e}")
        
        return True
    except Exception as e:
        logger.error(f"Ошибка при заполнении базы данных начальными данными: {e}")
        return False

def init_dynamodb():
    """Инициализировать DynamoDB."""
    try:
        # Создать таблицы, если они не существуют
        tables_created = create_tables()
        logger.info(f"Создано таблиц: {tables_created}")
        
        # Заполнить базу данных начальными данными, если нужно
        if tables_created > 0:
            populate_default_data()
        
        return True
    except Exception as e:
        logger.error(f"Ошибка при инициализации DynamoDB: {e}")
        return False