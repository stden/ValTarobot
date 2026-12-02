"""
Service for Tarot reading operations.
This service handles all operations related to Tarot readings, including:
- Creating readings
- Retrieving reading history
- Analyzing readings
"""
import logging
from typing import Optional, Dict, Any, List, Union

from dynamo_models import ReadingModel, CardMap

# Setup logging
logger = logging.getLogger(__name__)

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
            logger.info(f"Created {layout_type} reading for user {telegram_id}")
            return reading.id
        
        logger.warning(f"Failed to create {layout_type} reading for user {telegram_id}")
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
        
        logger.info(f"Retrieved {len(result)} readings for user {telegram_id}")
        return result
    except Exception as e:
        logger.error(f"Error getting readings for user {telegram_id}: {e}")
        return []

def get_reading(reading_id: str) -> Optional[Dict[str, Any]]:
    """
    Get a specific reading by ID.
    
    Args:
        reading_id: The ID of the reading
        
    Returns:
        Optional[Dict[str, Any]]: The reading data, or None if not found
    """
    try:
        reading = ReadingModel.get(reading_id)
        
        result = {
            'id': reading.id,
            'telegram_id': reading.telegram_id,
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
        }
        
        logger.info(f"Retrieved reading {reading_id}")
        return result
    except ReadingModel.DoesNotExist:
        logger.warning(f"Reading {reading_id} not found")
        return None
    except Exception as e:
        logger.error(f"Error getting reading {reading_id}: {e}")
        return None