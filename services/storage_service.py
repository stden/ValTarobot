"""
Service for storage operations.
This service handles all operations related to storage, including:
- Initializing the database
- Creating and updating records
- Retrieving records
"""
import logging
from typing import Optional, Dict, Any, List, Union

from config import get_db_config

# Setup logging
logger = logging.getLogger(__name__)

def _get_db_adapter():
    """Get the appropriate database adapter based on configuration."""
    db_config = get_db_config()

    if db_config['type'] == 'postgresql':
        from services import storage_service_postgresql as adapter
    else:
        from services import storage_service_dynamodb as adapter

    return adapter

def initialize_database() -> bool:
    """
    Initialize the database.

    Returns:
        bool: True if initialization was successful, False otherwise
    """
    return _get_db_adapter().initialize_database()

def get_text(key: str, **kwargs) -> str:
    """
    Get a text from the database and format it with the given kwargs.

    Args:
        key: The key of the text to get
        **kwargs: The values to format the text with

    Returns:
        str: The formatted text
    """
    return _get_db_adapter().get_text(key, **kwargs)

def get_all_texts() -> Dict[str, str]:
    """
    Get all texts from the database.

    Returns:
        Dict[str, str]: A dictionary of all texts
    """
    return _get_db_adapter().get_all_texts()

def update_text(key: str, text: str) -> bool:
    """
    Update a text in the database.

    Args:
        key: The key of the text to update
        text: The new text

    Returns:
        bool: True if the update was successful, False otherwise
    """
    return _get_db_adapter().update_text(key, text)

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
    return _get_db_adapter().create_text(key, text, description)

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
    return _get_db_adapter().create_reading(
        telegram_id, layout_type, cards, question, interpretation
    )

def get_user_readings(telegram_id: int, limit: int = 10) -> List[Dict[str, Any]]:
    """
    Get readings for a user.

    Args:
        telegram_id: The Telegram ID of the user
        limit: The maximum number of readings to return

    Returns:
        List[Dict[str, Any]]: A list of readings
    """
    return _get_db_adapter().get_user_readings(telegram_id, limit)

def register_user(
    telegram_id: int,
    username: Optional[str] = None,
    first_name: Optional[str] = None,
    last_name: Optional[str] = None,
    display_name: Optional[str] = None,
    gender: Optional[str] = None
) -> bool:
    """
    Register a user or update existing user info.

    Args:
        telegram_id: Telegram user ID
        username: Username (optional)
        first_name: First name (optional)
        last_name: Last name (optional)
        display_name: Display name (optional)
        gender: Gender (optional)

    Returns:
        bool: True if successful, False otherwise
    """
    return _get_db_adapter().register_user(
        telegram_id, username, first_name, last_name, display_name, gender
    )

def get_user(telegram_id: int) -> Optional[Dict[str, Any]]:
    """
    Get user by telegram_id.

    Args:
        telegram_id: Telegram user ID

    Returns:
        Optional[Dict[str, Any]]: User data or None if not found
    """
    return _get_db_adapter().get_user(telegram_id)

def save_user_message(
    telegram_id: int,
    message_id: str,
    message_text: Optional[str] = None,
    message_type: str = "text",
    command: Optional[str] = None,
    callback_data: Optional[str] = None
) -> bool:
    """
    Save user message to database.

    Args:
        telegram_id: Telegram user ID
        message_id: Unique message ID from Telegram
        message_text: Message text content
        message_type: Type of message (text, command, callback, etc.)
        command: Command name if message is a command
        callback_data: Callback data if message is a callback query

    Returns:
        bool: True if saved successfully, False otherwise
    """
    return _get_db_adapter().save_user_message(
        telegram_id, message_id, message_text, message_type, command, callback_data
    )

def save_bot_message(
    telegram_id: int,
    message_id: str,
    message_text: Optional[str] = None,
    message_type: str = "text"
) -> bool:
    """
    Save bot response message to database.

    Args:
        telegram_id: Telegram user ID
        message_id: Unique message ID from Telegram
        message_text: Bot response text
        message_type: Type of message (text, reply, etc.)

    Returns:
        bool: True if saved successfully, False otherwise
    """
    return _get_db_adapter().save_bot_message(
        telegram_id, message_id, message_text, message_type
    )
