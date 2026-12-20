"""
Models package for DynamoDB models.

This package contains all the DynamoDB models used in the application.
The models are imported here to maintain backward compatibility with
existing code that imports from dynamo_models.py.
"""

# Import all models from their respective files
from models.bot_text_model import BotTextModel
from models.button_model import ButtonModel
from models.card_model import CardMap, CardModel
from models.openai_prompt_model import OpenAIPromptModel
from models.reading_model import ReadingModel
from models.user_message_model import UserMessageModel
from models.user_model import UserModel

# Import utility functions
from models.utils import create_tables, init_dynamodb, populate_default_data

# Export all models and functions
__all__ = [
    'CardModel',
    'CardMap',
    'UserModel',
    'ReadingModel',
    'BotTextModel',
    'ButtonModel',
    'OpenAIPromptModel',
    'UserMessageModel',
    'create_tables',
    'populate_default_data',
    'init_dynamodb',
]
