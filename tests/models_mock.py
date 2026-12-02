"""
Мок-модели для тестирования.
Предоставляет заглушки для всех моделей данных, используемых в приложении.
"""
from unittest.mock import MagicMock

# Базовый класс для всех моделей
class BaseMock:
    def __init__(self, **kwargs):
        for key, value in kwargs.items():
            setattr(self, key, value)
    
    def save(self):
        return self
    
    @classmethod
    def get(cls, *args, **kwargs):
        return cls()
    
    @classmethod
    def query(cls, *args, **kwargs):
        mock_items = [cls() for _ in range(3)]
        return mock_items
    
    @classmethod
    def scan(cls, *args, **kwargs):
        mock_items = [cls() for _ in range(5)]
        return mock_items
    
    def update(self, *args, **kwargs):
        return self
    
    def delete(self, *args, **kwargs):
        return self

# Модель карты Таро
class TarotCard(BaseMock):
    card_id = "major-0"
    name = "Шут"
    name_en = "The Fool"
    arcana = "major"
    suit = None
    value = 0
    description = "Начало пути, спонтанность, невинность, потенциал"
    image_url = "https://example.com/tarot/images/major-0.jpg"
    keywords = ["Начало", "спонтанность", "невинность", "потенциал"]

# Модель пользователя
class User(BaseMock):
    telegram_id = 123456789
    username = "test_user"
    first_name = "Test"
    last_name = "User"
    gender = "male"
    language_code = "ru"
    is_premium = False
    daily_card_last_date = "2025-04-15"
    readings_count = 5

# Модель расклада
class Reading(BaseMock):
    reading_id = "test-reading-id"
    telegram_id = 123456789
    type = "daily"
    question = None
    cards = [{"card_id": "major-0", "position": "daily"}]
    interpretation = "Тестовая интерпретация"
    created_at = "2025-04-15T10:15:00"

# Модель текста бота
class BotText(BaseMock):
    key = "start_message"
    text = "Привет! Я тестовый бот."
    created_at = "2025-04-15T10:15:00"
    updated_at = "2025-04-15T10:15:00"

# Модель кнопки
class Button(BaseMock):
    key = "daily_card"
    text = "Карта дня"
    is_visible = True
    created_at = "2025-04-15T10:15:00"
    updated_at = "2025-04-15T10:15:00"

# Модель платежа
class Payment(BaseMock):
    payment_id = "test-payment-id"
    telegram_id = 123456789
    stripe_payment_id = "pi_test123456789"
    amount = 19900
    currency = "rub"
    status = "paid"
    product_id = "daily_enhanced"
    product_name = "Расширенное толкование карты дня"
    reading_id = None
    created_at = "2025-04-15T10:15:00"
    updated_at = "2025-04-15T10:15:00"

# Модель промпта для OpenAI
class OpenAIPrompt(BaseMock):
    prompt_id = "daily_card_interpretation"
    title = "Интерпретация карты дня"
    prompt_text = "Шаблон промпта для интерпретации карты дня"
    system_prompt = "Системный промпт"
    model = "gpt-4"
    temperature = 0.7
    max_tokens = 500
    created_at = "2025-04-15T10:15:00"
    updated_at = "2025-04-15T10:15:00"

# Модель сообщения пользователя
class UserMessage(BaseMock):
    message_id = "test-message-id"
    telegram_id = 123456789
    text = "Тестовое сообщение"
    created_at = "2025-04-15T10:15:00"

# Словарь моделей для легкого доступа
MODELS = {
    'TarotCard': TarotCard,
    'User': User,
    'Reading': Reading,
    'BotText': BotText,
    'Button': Button,
    'Payment': Payment,
    'OpenAIPrompt': OpenAIPrompt,
    'UserMessage': UserMessage,
}
