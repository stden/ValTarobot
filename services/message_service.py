"""
Service for message operations.
This service handles all operations related to messages, including:
- Saving user messages to the database
- Saving bot messages to the database
- Retrieving message history
"""
import logging
from typing import Optional, Dict, Any, List

from dynamo_models import UserMessageModel

# Setup logging
logger = logging.getLogger(__name__)

def save_user_message(
    telegram_id: int,
    chat_id: int,
    message_text: str,
    message_type: str = "text",
    additional_data: Optional[Dict[str, Any]] = None
) -> bool:
    """
    Save a user message to the database.
    
    Args:
        telegram_id: The Telegram ID of the user
        chat_id: The ID of the chat
        message_text: The text of the message
        message_type: The type of the message (text, command, callback)
        additional_data: Additional data to save with the message
        
    Returns:
        bool: True if the message was saved successfully, False otherwise
    """
    try:
        message = UserMessageModel.save_user_message(
            telegram_id=telegram_id,
            chat_id=chat_id,
            message_text=message_text,
            message_type=message_type,
            additional_data=additional_data
        )
        return message is not None
    except Exception as e:
        logger.error(f"Error saving user message for user {telegram_id}: {e}")
        return False

def save_bot_message(
    telegram_id: int,
    chat_id: int,
    message_text: str,
    message_type: str = "text",
    additional_data: Optional[Dict[str, Any]] = None
) -> bool:
    """
    Save a bot message to the database.
    
    Args:
        telegram_id: The Telegram ID of the user
        chat_id: The ID of the chat
        message_text: The text of the message
        message_type: The type of the message (text, command, callback)
        additional_data: Additional data to save with the message
        
    Returns:
        bool: True if the message was saved successfully, False otherwise
    """
    try:
        message = UserMessageModel.save_bot_message(
            telegram_id=telegram_id,
            chat_id=chat_id,
            message_text=message_text,
            message_type=message_type,
            additional_data=additional_data
        )
        return message is not None
    except Exception as e:
        logger.error(f"Error saving bot message for user {telegram_id}: {e}")
        return False

def get_user_messages(telegram_id: int, limit: int = 10) -> List[Dict[str, Any]]:
    """
    Get messages for a user.
    
    Args:
        telegram_id: The Telegram ID of the user
        limit: The maximum number of messages to return
        
    Returns:
        List[Dict[str, Any]]: A list of messages
    """
    try:
        # This is a placeholder - the actual implementation would depend on
        # the UserMessageModel having a method to get messages for a user
        # For now, we'll just return an empty list
        return []
    except Exception as e:
        logger.error(f"Error getting messages for user {telegram_id}: {e}")
        return []

def get_chat_history(telegram_id: int, limit: int = 10) -> List[Dict[str, Any]]:
    """
    Get the chat history for a user.
    
    Args:
        telegram_id: The Telegram ID of the user
        limit: The maximum number of messages to return
        
    Returns:
        List[Dict[str, Any]]: A list of messages in the chat
    """
    try:
        # This is a placeholder - the actual implementation would depend on
        # the UserMessageModel having a method to get chat history
        # For now, we'll just return an empty list
        return []
    except Exception as e:
        logger.error(f"Error getting chat history for user {telegram_id}: {e}")
        return []