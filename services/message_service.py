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

def _get_user_messages_internal(telegram_id: int, limit: int = 10) -> List[Dict[str, Any]]:
    """
    Internal helper function to get messages for a user.
    This function exists to make testing easier.

    Args:
        telegram_id: The Telegram ID of the user
        limit: The maximum number of messages to return

    Returns:
        List[Dict[str, Any]]: A list of messages
    """
    try:
        # Query for messages from this user
        messages = list(UserMessageModel.scan(
            filter_condition=(UserMessageModel.telegram_id == telegram_id) & 
                            (UserMessageModel.is_bot_message == False),
            limit=limit
        ))

        # Sort by timestamp, newest first
        messages.sort(key=lambda x: x.timestamp, reverse=True)

        # Convert to dictionaries
        result = []
        for message in messages:
            result.append({
                'message_id': message.message_id,
                'telegram_id': message.telegram_id,
                'chat_id': message.chat_id,
                'message_text': message.message_text,
                'message_type': message.message_type,
                'timestamp': message.timestamp,
                'is_bot_message': message.is_bot_message,
                'response_to': message.response_to,
                'additional_data': message.additional_data
            })

        return result
    except Exception as e:
        logger.error(f"Error in _get_user_messages_internal for user {telegram_id}: {e}")
        return []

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
        return _get_user_messages_internal(telegram_id, limit)
    except Exception as e:
        logger.error(f"Error getting messages for user {telegram_id}: {e}")
        return []

def _get_chat_history_internal(telegram_id: int, limit: int = 10) -> List[Dict[str, Any]]:
    """
    Internal helper function to get chat history for a user.
    This function exists to make testing easier.

    Args:
        telegram_id: The Telegram ID of the user
        limit: The maximum number of messages to return

    Returns:
        List[Dict[str, Any]]: A list of messages in the chat
    """
    try:
        # Query for all messages (both user and bot) for this user
        messages = list(UserMessageModel.scan(
            filter_condition=(UserMessageModel.telegram_id == telegram_id),
            limit=limit * 2  # Get more messages to account for both user and bot messages
        ))

        # Sort by timestamp, newest first
        messages.sort(key=lambda x: x.timestamp, reverse=True)

        # Limit to the requested number of messages
        messages = messages[:limit]

        # Convert to dictionaries
        result = []
        for message in messages:
            result.append({
                'message_id': message.message_id,
                'telegram_id': message.telegram_id,
                'chat_id': message.chat_id,
                'message_text': message.message_text,
                'message_type': message.message_type,
                'timestamp': message.timestamp,
                'is_bot_message': message.is_bot_message,
                'response_to': message.response_to,
                'additional_data': message.additional_data
            })

        return result
    except Exception as e:
        logger.error(f"Error in _get_chat_history_internal for user {telegram_id}: {e}")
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
        return _get_chat_history_internal(telegram_id, limit)
    except Exception as e:
        logger.error(f"Error getting chat history for user {telegram_id}: {e}")
        return []
