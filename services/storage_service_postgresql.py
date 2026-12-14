"""
Service for storage operations using PostgreSQL.
"""
import logging
from typing import Optional, Dict, Any, List
from datetime import datetime

from db_postgresql import db_manager
from models.postgresql_models import BotText, Reading, Card, User, ReadingCard, UserMessage

logger = logging.getLogger(__name__)

def initialize_database() -> bool:
    try:
        db_manager.init_db()
        logger.info("PostgreSQL initialized successfully")
        return True
    except Exception as e:
        logger.error(f"Error initializing PostgreSQL: {e}")
        return False

def get_text(key: str, **kwargs) -> str:
    try:
        with db_manager.get_session() as session:
            bot_text = session.query(BotText).filter_by(key=key).first()
            if bot_text:
                text = bot_text.text
                # Format text with kwargs if provided
                if kwargs:
                    try:
                        text = text.format(**kwargs)
                    except KeyError as e:
                        logger.warning(f"Missing format key for text {key}: {e}")
                return text
            else:
                logger.warning(f"Text not found for key: {key}")
                return f"Missing text: {key}"
    except Exception as e:
        logger.error(f"Error getting text with key {key}: {e}")
        return f"Missing text: {key}"

def get_all_texts() -> Dict[str, str]:
    try:
        with db_manager.get_session() as session:
            texts = session.query(BotText).all()
            return {text.key: text.text for text in texts}
    except Exception as e:
        logger.error(f"Error getting all texts: {e}")
        return {}

def update_text(key: str, text: str) -> bool:
    try:
        with db_manager.get_session() as session:
            bot_text = session.query(BotText).filter_by(key=key).first()
            if bot_text:
                bot_text.text = text
                bot_text.updated_at = datetime.utcnow()
                return True
            return False
    except Exception as e:
        logger.error(f"Error updating text with key {key}: {e}")
        return False

def create_text(key: str, text: str, description: Optional[str] = None) -> bool:
    try:
        with db_manager.get_session() as session:
            bot_text = BotText(key=key, text=text, description=description)
            session.add(bot_text)
            return True
    except Exception as e:
        logger.error(f"Error creating text with key {key}: {e}")
        return False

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
    try:
        with db_manager.get_session() as session:
            user = session.query(User).filter_by(telegram_id=telegram_id).first()

            if user:
                # Update existing user
                if username is not None:
                    user.username = username
                if first_name is not None:
                    user.first_name = first_name
                if last_name is not None:
                    user.last_name = last_name
                if display_name is not None:
                    user.display_name = display_name
                if gender is not None:
                    user.gender = gender
                user.updated_at = datetime.utcnow()
                logger.info(f"Updated user {telegram_id}")
            else:
                # Create new user
                user = User(
                    telegram_id=telegram_id,
                    username=username,
                    first_name=first_name,
                    last_name=last_name,
                    display_name=display_name,
                    gender=gender
                )
                session.add(user)
                logger.info(f"Created new user {telegram_id}")

            return True
    except Exception as e:
        logger.error(f"Error registering user {telegram_id}: {e}")
        return False

def get_user(telegram_id: int) -> Optional[Dict[str, Any]]:
    """
    Get user by telegram_id.

    Args:
        telegram_id: Telegram user ID

    Returns:
        Optional[Dict[str, Any]]: User data or None if not found
    """
    try:
        with db_manager.get_session() as session:
            user = session.query(User).filter_by(telegram_id=telegram_id).first()
            if not user:
                return None

            return {
                'telegram_id': user.telegram_id,
                'username': user.username,
                'first_name': user.first_name,
                'last_name': user.last_name,
                'display_name': user.display_name,
                'gender': user.gender,
                'language_code': user.language_code,
                'is_active': user.is_active,
                'is_premium': user.is_premium,
                'onboarding_completed': user.onboarding_completed if hasattr(user, 'onboarding_completed') else True,
                'created_at': user.created_at,
                'updated_at': user.updated_at,
                'last_daily_reading': user.last_daily_reading,
                'can_read_daily': user.can_read_daily
            }
    except Exception as e:
        logger.error(f"Error getting user {telegram_id}: {e}")
        return None

def create_reading(
    telegram_id: int,
    layout_type: str,
    cards: List[Dict[str, Any]],
    question: Optional[str] = None,
    interpretation: Optional[str] = None
) -> Optional[str]:
    try:
        with db_manager.get_session() as session:
            # Find user
            user = session.query(User).filter_by(telegram_id=telegram_id).first()
            if not user:
                logger.error(f"User with telegram_id {telegram_id} not found")
                return None

            # Create reading
            reading = Reading(
                user_id=user.id,
                layout_type=layout_type,
                question=question,
                interpretation=interpretation,
                timestamp=datetime.utcnow()
            )
            session.add(reading)
            session.flush()  # Get reading ID

            # Add cards to reading
            for card_data in cards:
                reading_card = ReadingCard(
                    reading_id=reading.id,
                    card_id=card_data.get('card_id'),
                    position=card_data.get('position', 0),
                    is_reversed=card_data.get('is_reversed', False)
                )
                session.add(reading_card)

            return str(reading.id)
    except Exception as e:
        logger.error(f"Error creating reading for user {telegram_id}: {e}")
        return None

def get_user_readings(telegram_id: int, limit: int = 10) -> List[Dict[str, Any]]:
    try:
        with db_manager.get_session() as session:
            user = session.query(User).filter_by(telegram_id=telegram_id).first()
            if not user:
                return []

            readings = session.query(Reading).filter_by(user_id=user.id)\
                .order_by(Reading.timestamp.desc()).limit(limit).all()

            result = []
            for reading in readings:
                reading_cards = session.query(ReadingCard).filter_by(reading_id=reading.id).all()
                cards_data = []
                for rc in reading_cards:
                    card = session.query(Card).filter_by(id=rc.card_id).first()
                    if card:
                        cards_data.append({
                            'card_id': card.id,
                            'name': card.name,
                            'position': rc.position,
                            'is_reversed': rc.is_reversed
                        })

                result.append({
                    'id': str(reading.id),
                    'layout_type': reading.layout_type,
                    'timestamp': reading.timestamp,
                    'question': reading.question,
                    'cards': cards_data,
                    'interpretation': reading.interpretation
                })

            return result
    except Exception as e:
        logger.error(f"Error getting readings for user {telegram_id}: {e}")
        return []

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
    try:
        with db_manager.get_session() as session:
            # Get user
            user = session.query(User).filter_by(telegram_id=telegram_id).first()
            if not user:
                logger.error(f"User {telegram_id} not found, cannot save message")
                return False

            # Check if message already exists
            existing = session.query(UserMessage).filter_by(message_id=str(message_id)).first()
            if existing:
                logger.debug(f"Message {message_id} already exists")
                return True

            # Create message
            message = UserMessage(
                message_id=str(message_id),
                user_id=user.id,
                message_text=message_text,
                message_type=message_type,
                command=command,
                callback_data=callback_data,
                created_at=datetime.utcnow()
            )
            session.add(message)
            logger.info(f"Saved user message from {telegram_id}: {message_type}")
            return True
    except Exception as e:
        logger.error(f"Error saving user message from {telegram_id}: {e}")
        return False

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
    try:
        with db_manager.get_session() as session:
            # Get user
            user = session.query(User).filter_by(telegram_id=telegram_id).first()
            if not user:
                logger.error(f"User {telegram_id} not found, cannot save bot message")
                return False

            # Check if message already exists
            existing = session.query(UserMessage).filter_by(message_id=str(message_id)).first()
            if existing:
                logger.debug(f"Bot message {message_id} already exists")
                return True

            # Create bot message (mark as bot_reply)
            message = UserMessage(
                message_id=str(message_id),
                user_id=user.id,
                message_text=message_text,
                message_type=f"bot_{message_type}",
                created_at=datetime.utcnow()
            )
            session.add(message)
            logger.info(f"Saved bot message to {telegram_id}: {message_type}")
            return True
    except Exception as e:
        logger.error(f"Error saving bot message to {telegram_id}: {e}")
        return False
