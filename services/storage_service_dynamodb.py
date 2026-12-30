"""
Service for storage operations using DynamoDB.
"""
import logging
from typing import Any

from dynamo_models import (
    BotTextModel,
    ReadingModel,
    init_dynamodb,
)

logger = logging.getLogger(__name__)

def initialize_database() -> bool:
    try:
        init_dynamodb()
        logger.info("DynamoDB initialized successfully")
        return True
    except Exception as e:
        logger.error(f"Error initializing DynamoDB: {e}")
        return False

def get_text(key: str, **kwargs) -> str:
    try:
        return BotTextModel.get_text(key, **kwargs)
    except Exception as e:
        logger.error(f"Error getting text with key {key}: {e}")
        return f"Missing text: {key}"

def get_all_texts() -> dict[str, str]:
    try:
        return BotTextModel.get_all_texts()
    except Exception as e:
        logger.error(f"Error getting all texts: {e}")
        return {}

def update_text(key: str, text: str) -> bool:
    try:
        return BotTextModel.update_text(key, text)
    except Exception as e:
        logger.error(f"Error updating text with key {key}: {e}")
        return False

def create_text(key: str, text: str, description: str | None = None) -> bool:
    try:
        text_obj = BotTextModel.create_text(key, text, description)
        return text_obj is not None
    except Exception as e:
        logger.error(f"Error creating text with key {key}: {e}")
        return False

def create_reading(
    telegram_id: int,
    layout_type: str,
    cards: list[dict[str, Any]],
    question: str | None = None,
    interpretation: str | None = None
) -> str | None:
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

def get_user_readings(telegram_id: int, limit: int = 10) -> list[dict[str, Any]]:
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
