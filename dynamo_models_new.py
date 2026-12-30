"""
Модели для работы с DynamoDB.

Этот модуль содержит модели для работы с DynamoDB, используя библиотеку PynamoDB.
Для улучшения организации кода, модели были перемещены в отдельные файлы в пакете models.
Этот файл обеспечивает обратную совместимость с существующим кодом.
"""

# Импортируем все модели из пакета models
from models.payment_model import PaymentModel

# Регистрируем все модели в менеджере базы данных
from db import DynamoDBManager

# Импортируем константы из base для обратной совместимости
from models.base import DYNAMODB_HOST, REGION, TABLE_PREFIX, logger
from models.bot_text_model import BotTextModel
from models.button_model import ButtonModel
from models.card_model import CardMap, CardModel
from models.openai_prompt_model import OpenAIPromptModel
from models.reading_model import ReadingModel
from models.user_message_model import UserMessageModel
from models.user_model import UserModel

# Импортируем утилиты
from models.utils import create_tables, init_dynamodb, populate_default_data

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

# Экспортируем все модели и функции
__all__ = [
    'CardModel',
    'CardMap',
    'UserModel',
    'ReadingModel',
    'BotTextModel',
    'ButtonModel',
    'OpenAIPromptModel',
    'UserMessageModel',
    'PaymentModel',
    'create_tables',
    'populate_default_data',
    'init_dynamodb',
    'REGION',
    'TABLE_PREFIX',
    'DYNAMODB_HOST',
    'logger'
]
