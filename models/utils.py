"""
Utility functions for DynamoDB models.

This module contains utility functions for creating tables and initializing data.
"""
from models.base import logger
from db import DynamoDBManager

# Import all models to ensure they are registered
from models.card_model import CardModel
from models.user_model import UserModel
from models.reading_model import ReadingModel
from models.bot_text_model import BotTextModel
from models.button_model import ButtonModel
from models.openai_prompt_model import OpenAIPromptModel
from models.user_message_model import UserMessageModel


def create_tables():
    """Create all DynamoDB tables."""
    logger.info("Creating DynamoDB tables...")
    # This function is a placeholder for future implementation


def populate_default_data():
    """Populate default data in DynamoDB tables."""
    logger.info("Populating default data...")
    # This function is a placeholder for future implementation


def init_dynamodb():
    """Initialize DynamoDB connection and create tables if needed."""
    DynamoDBManager.ensure_initialized()
    return True