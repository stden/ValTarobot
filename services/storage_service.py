"""
Service for storage operations.
This service handles all operations related to storage, including:
- Initializing the database
- Creating and updating records
- Retrieving records
"""
import logging
from typing import Optional, Dict, Any, List, Union

from dynamo_models import (
    init_dynamodb, UserModel, ReadingModel, CardModel, 
    BotTextModel, OpenAIPromptModel, ButtonModel
)

# Setup logging
logger = logging.getLogger(__name__)

def initialize_database() -> bool:
    """
    Initialize the database.
    
    Returns:
        bool: True if initialization was successful, False otherwise
    """
    try:
        init_dynamodb()
        logger.info("Database initialized successfully")
        return True
    except Exception as e:
        logger.error(f"Error initializing database: {e}")
        return False

def get_text(key: str, **kwargs) -> str:
    """
    Get a text from the database and format it with the given kwargs.
    
    Args:
        key: The key of the text to get
        **kwargs: The values to format the text with
        
    Returns:
        str: The formatted text
    """
    try:
        return BotTextModel.get_text(key, **kwargs)
    except Exception as e:
        logger.error(f"Error getting text with key {key}: {e}")
        return f"Missing text: {key}"

def get_all_texts() -> Dict[str, str]:
    """
    Get all texts from the database.
    
    Returns:
        Dict[str, str]: A dictionary of all texts
    """
    try:
        return BotTextModel.get_all_texts()
    except Exception as e:
        logger.error(f"Error getting all texts: {e}")
        return {}

def update_text(key: str, text: str) -> bool:
    """
    Update a text in the database.
    
    Args:
        key: The key of the text to update
        text: The new text
        
    Returns:
        bool: True if the update was successful, False otherwise
    """
    try:
        return BotTextModel.update_text(key, text)
    except Exception as e:
        logger.error(f"Error updating text with key {key}: {e}")
        return False

def create_text(key: str, text: str, description: Optional[str] = None) -> bool:
    """
    Create a new text in the database.
    
    Args:
        key: The key of the text to create
        text: The text
        description: A description of the text (optional)
        
    Returns:
        bool: True if the creation was successful, False otherwise
    """
    try:
        text_obj = BotTextModel.create_text(key, text, description)
        return text_obj is not None
    except Exception as e:
        logger.error(f"Error creating text with key {key}: {e}")
        return False

def create_reading(
    telegram_id: int,
    layout_type: str,
    cards: List[Dict[str, Any]],
    question: Optional[str] = None,
    interpretation: Optional[str] = None
) -> Optional[str]:
    """
    Create a new reading in the database.
    
    Args:
        telegram_id: The Telegram ID of the user
        layout_type: The type of layout (single, three, celtic)
        cards: A list of cards in the reading, each with position and orientation
        question: The question asked by the user (optional)
        interpretation: The interpretation of the reading (optional)
        
    Returns:
        Optional[str]: The ID of the created reading, or None if creation failed
    """
    try:
        reading = ReadingModel.create_reading(
            telegram_id=telegram_id,
            layout_type=layout_type,
            cards=cards,
            question=question,
            interpretation=interpretation
        )
        
        if reading:
            return reading.id
        return None
    except Exception as e:
        logger.error(f"Error creating reading for user {telegram_id}: {e}")
        return None

def get_user_readings(telegram_id: int, limit: int = 10) -> List[Dict[str, Any]]:
    """
    Get readings for a user.
    
    Args:
        telegram_id: The Telegram ID of the user
        limit: The maximum number of readings to return
        
    Returns:
        List[Dict[str, Any]]: A list of readings
    """
    try:
        readings = ReadingModel.get_user_readings(telegram_id, limit)
        
        result = []
        for reading in readings:
            result.append({
                'id': reading.id,
                'layout_type': reading.layout_type,
                'timestamp': reading.timestamp,
                'question': reading.question,
                'cards': [
                    {
                        'card_id': card.card_id,
                        'name': card.name,
                        'position': card.position,
                        'is_reversed': card.is_reversed
                    } for card in reading.cards
                ],
                'interpretation': reading.interpretation
            })
        
        return result
    except Exception as e:
        logger.error(f"Error getting readings for user {telegram_id}: {e}")
        return []