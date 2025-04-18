import logging
import os
import random
from datetime import datetime, timedelta

import requests
from sqlalchemy.orm import Session

from models import User, Card, Reading, ReadingCard, DailyReading

logger = logging.getLogger(__name__)


def get_or_create_user(session: Session, telegram_user):
    """
    Get existing user or create a new one.

    Args:
        session: SQLAlchemy database session
        telegram_user: Telegram user object

    Returns:
        User: Database user object
    """
    user = session.query(User).filter_by(telegram_id=telegram_user.id).first()

    if not user:
        user = User(
            telegram_id=telegram_user.id,
            username=telegram_user.username,
            first_name=telegram_user.first_name,
            last_name=telegram_user.last_name
        )
        session.add(user)
        session.commit()
        logger.info(f"Created new user with telegram_id {telegram_user.id}")

    return user


def random_card_selection(session: Session, count: int = 1):
    """
    Select random cards from the database.

    Args:
        session: SQLAlchemy database session
        count: Number of cards to select

    Returns:
        list: List of Card objects
    """
    all_cards = session.query(Card).all()

    if len(all_cards) < count:
        logger.error(f"Not enough cards in database. Requested {count}, available {len(all_cards)}")
        return []

    return random.sample(all_cards, count)


def create_reading(session: Session, user, layout_type, question=None):
    """
    Create a new tarot reading.

    Args:
        session: SQLAlchemy database session
        user: User object
        layout_type: Type of layout ("single", "three", "celtic")
        question: Optional question asked by user

    Returns:
        Reading: Created reading object with cards
    """
    reading = Reading(
        user_id=user.id,
        layout_type=layout_type,
        question=question
    )
    session.add(reading)
    session.flush()  # Get the reading ID without committing

    # Determine number of cards by layout type
    if layout_type == "single":
        num_cards = 1
        positions = ["present"]
    elif layout_type == "three":
        num_cards = 3
        positions = ["past", "present", "future"]
    elif layout_type == "celtic":
        num_cards = 10
        positions = [
            "present", "challenge", "foundation", "past", "crown",
            "future", "self", "environment", "hopes", "outcome"
        ]
    else:
        num_cards = 1
        positions = ["present"]

    # Select random cards
    cards = random_card_selection(session, num_cards)

    # Create reading cards with positions
    for i, card in enumerate(cards):
        position = positions[i] if i < len(positions) else f"position_{i}"
        is_reversed = random.choice([True, False])

        reading_card = ReadingCard(
            reading_id=reading.id,
            card_id=card.id,
            position=position,
            is_reversed=is_reversed
        )
        session.add(reading_card)

    session.commit()
    logger.info(f"Created new {layout_type} reading for user {user.id}")

    # Reload the reading with cards
    return session.query(Reading).filter_by(id=reading.id).first()


def format_card_meaning(session, card, is_reversed):
    """
    Format card meaning based on orientation.

    Args:
        session: SQLAlchemy database session
        card: Card object
        is_reversed: Boolean indicating if card is reversed

    Returns:
        str: Card meaning text
    """
    from bot_texts import get_text

    if is_reversed:
        orientation = get_text(session, "reversed")
        meaning = card.reversed_meaning
    else:
        orientation = get_text(session, "upright")
        meaning = card.upright_meaning

    return get_text(session, "card_full_format", name=card.name, orientation=orientation,
                    description=card.description, meaning=meaning)


def check_daily_reading(session: Session, user):
    """
    Check if user can do a daily reading.

    Args:
        session: SQLAlchemy database session
        user: User object

    Returns:
        tuple: (can_read, last_reading_datetime or None)
    """
    try:
        daily = session.query(DailyReading).filter_by(user_id=user.id).first()

        if not daily:
            # First time doing daily reading
            logger.debug(f"First daily reading for user {user.id}")
            return True, None

        # Используем UTC для сравнения дат
        from datetime import timezone
        now = datetime.now(timezone.utc)

        # Обеспечиваем, что last_reading имеет timezone информацию
        last_reading_time = daily.last_reading
        if last_reading_time.tzinfo is None:
            # Если в базе хранится naive datetime, делаем его aware с UTC
            last_reading_time = last_reading_time.replace(tzinfo=timezone.utc)

        time_since_last = now - last_reading_time
        logger.debug(f"Time since last daily reading: {time_since_last.total_seconds() / 3600:.2f} hours")

        # Can read again after 24 hours
        if time_since_last.total_seconds() > 24 * 60 * 60:
            return True, last_reading_time

        return False, last_reading_time
    except Exception as e:
        logger.error(f"Database error: {str(e)}")
        # В случае ошибки разрешаем гадание
        return True, None


def update_daily_reading(session: Session, user):
    """
    Update or create daily reading record.

    Args:
        session: SQLAlchemy database session
        user: User object
    """
    try:
        from datetime import timezone
        now = datetime.now(timezone.utc)

        daily = session.query(DailyReading).filter_by(user_id=user.id).first()

        if daily:
            daily.last_reading = now
        else:
            daily = DailyReading(
                user_id=user.id,
                last_reading=now
            )
            session.add(daily)

        session.commit()
        logger.info(f"Updated daily reading for user {user.id}")
    except Exception as e:
        logger.error(f"Error updating daily reading: {str(e)}")
        session.rollback()


def get_user_history(session: Session, user, limit=10):
    """
    Get user's reading history.

    Args:
        session: SQLAlchemy database session
        user: User object
        limit: Maximum number of readings to return

    Returns:
        list: List of Reading objects
    """
    readings = session.query(Reading).filter_by(user_id=user.id).order_by(
        Reading.timestamp.desc()
    ).limit(limit).all()

    return readings


def format_reading_time_until_next(last_reading):
    """
    Format time until next daily reading is available.

    Args:
        last_reading: Datetime of last reading

    Returns:
        str: Formatted time string
    """
    now = datetime.now(last_reading.tzinfo)
    next_available = last_reading + timedelta(days=1)

    time_remaining = next_available - now

    hours, remainder = divmod(time_remaining.total_seconds(), 3600)
    minutes, seconds = divmod(remainder, 60)

    return f"{int(hours)}h {int(minutes)}m"


def logTG(error: str):
    """
    Send error message to Telegram bot for logging purposes.

    Args:
        error: Error message to send
    """
    try:
        token = os.environ.get('TELEGRAM_BOT_LOG')
        if not token:
            logger.error("TELEGRAM_BOT_LOG environment variable not set")
            return

        telegram_api_url = f"https://api.telegram.org/bot{token}/sendMessage"
        payload = {'chat_id': 7098803, 'text': error, 'parse_mode': 'HTML'}

        # Add timeout to prevent hanging
        response = requests.post(telegram_api_url, data=payload, timeout=10)
        if response.status_code == 200:
            logger.debug("Error message sent to Telegram successfully")
        else:
            logger.error(f"Failed to send error message to Telegram: {response.status_code} - {response.text}")
    except Exception as e:
        logger.error(f"Error sending message to Telegram: {str(e)}")
