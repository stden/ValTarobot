"""
Service for Tarot card operations.
Handles card retrieval, daily card availability, and other card-related functionality.
"""
import random
from datetime import datetime, timezone, date
from typing import Dict, List, Tuple, Optional, Any, TypedDict

from logging_config import logger
from dynamo_models import CardModel
from services.storage_service import get_user


# Constants for default card values
class CardData(TypedDict):
    id: int
    name: str
    description: str
    upright_meaning: str
    reversed_meaning: str
    image_url: Optional[str]


DEFAULT_CARD_NOT_FOUND: CardData = {
    "id": 0,
    "name": "Unknown Card",
    "description": "No cards available in the database",
    "upright_meaning": "",
    "reversed_meaning": "",
    "image_url": None
}

DEFAULT_CARD_ERROR: CardData = {
    "id": 0,
    "name": "Error Card",
    "description": "An error occurred while retrieving the card",
    "upright_meaning": "",
    "reversed_meaning": "",
    "image_url": None
}


def get_current_utc_date():
    """Get the current date in UTC timezone."""
    return datetime.now(timezone.utc).date()


def get_random_card_data() -> Tuple[CardData, bool]:
    """
    Get a random card from the database along with its orientation.

    Returns:
        Tuple: (card_data, is_reversed)
            card_data: Dictionary with card information
            is_reversed: Boolean indicating if the card is reversed
    """
    try:
        # Get all cards from the database
        cards = list(CardModel.scan())

        if not cards:
            logger.warning("No cards found in the database")
            return DEFAULT_CARD_NOT_FOUND, False

        # Select a random card
        random_card = random.choice(cards)

        # Determine if the card is reversed (50% chance)
        is_reversed = random.choice([True, False])

        # Convert to dictionary
        card_data: CardData = {
            "id": random_card.key,
            "name": random_card.name,
            "description": random_card.description,
            "upright_meaning": random_card.upright_meaning,
            "reversed_meaning": random_card.reversed_meaning,
            "image_url": random_card.image_url
        }

        return card_data, is_reversed

    except Exception as e:
        logger.error(f"Error getting random card: {e}")
        return DEFAULT_CARD_ERROR, False


def get_random_card() -> Tuple[CardData, bool]:
    """
    Get a random card from the database.
    Wrapper for get_random_card_data with additional logging.

    Returns:
        Tuple: (card_data, is_reversed)
            card_data: Dictionary with card information
            is_reversed: Boolean indicating if the card is reversed
    """
    card, is_reversed = get_random_card_data()
    orientation = "reversed" if is_reversed else "upright"
    logger.info(f"Selected random card: {card['name']} ({orientation})")
    return card, is_reversed


def get_card_by_id(card_id: int) -> Optional[CardData]:
    """
    Get a specific card by its ID.

    Args:
        card_id: The ID of the card to retrieve

    Returns:
        CardData with card information or None if not found
    """
    try:
        card = CardModel.get_card_by_id(card_id)
        if not card:
            logger.warning(f"Card with ID {card_id} not found")
            return None
        return card
    except Exception as e:
        logger.error(f"Error getting card {card_id}: {e}")
        return None


def _normalize_last_reading(raw_value: Any) -> Optional[datetime]:
    """Convert stored last reading values to timezone-aware datetimes."""
    if not raw_value:
        return None

    if isinstance(raw_value, datetime):
        return raw_value if raw_value.tzinfo else raw_value.replace(tzinfo=timezone.utc)

    if isinstance(raw_value, date):
        return datetime.combine(raw_value, datetime.min.time()).replace(tzinfo=timezone.utc)

    if isinstance(raw_value, str):
        try:
            parsed = datetime.fromisoformat(raw_value)
        except ValueError:
            logger.warning("Unable to parse last reading value '%s'", raw_value)
            return None
        return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)

    logger.debug("Unsupported last_reading type '%s'", type(raw_value))
    return None


def check_daily_card_availability(telegram_id: int) -> Tuple[bool, Optional[str]]:
    """
    Check if a user can receive their daily card.

    Args:
        telegram_id: Telegram ID of the user

    Returns:
        Tuple[bool, Optional[str]]:
            - First element: True if the user can receive a daily card, False otherwise
            - Second element: Time until next card is available (if False) or None (if True)
    """
    try:
        # Get the user from PostgreSQL via storage_service
        user_data = get_user(telegram_id)

        # If user doesn't exist or has no last_daily_reading, they can read
        if not user_data:
            logger.info(f"User {telegram_id} not found, allowing daily card")
            return True, None

        can_read_daily = user_data.get("can_read_daily")
        last_reading = _normalize_last_reading(
            user_data.get("last_daily_reading") or user_data.get("last_reading_date")
        )

        # If storage layer already confirms availability, trust it
        if can_read_daily is True:
            logger.debug(
                "User %s allowed by storage can_read_daily flag", telegram_id
            )
            return True, None

        if not last_reading:
            if can_read_daily is False:
                logger.info(
                    "User %s flagged as unavailable for daily reading without timestamp",
                    telegram_id
                )
                return False, None
            return True, None

        today = get_current_utc_date()
        if last_reading.date() < today:
            logger.debug(
                "User %s last reading %s is before today %s", telegram_id, last_reading, today
            )
            return True, None

        from utils import format_reading_time_until_next

        time_until = format_reading_time_until_next(last_reading)
        logger.info(
            "User %s must wait %s until next daily card", telegram_id, time_until
        )
        return False, time_until

    except Exception as e:
        logger.error(f"Error checking daily card availability for user {telegram_id}: {e}")
        return True, None  # Allow card on error to not block users


def update_or_create_user_reading_date(telegram_id: int) -> None:
    """
    Update an existing user's last reading date or create a new user.

    Args:
        telegram_id: Telegram ID of the user
    """
    from config import get_db_config

    db_config = get_db_config()
    if db_config.get("type") != "postgresql":
        logger.debug(
            "Skipping last_daily_reading update for user %s due to non-PostgreSQL backend",
            telegram_id
        )
        return

    from db_postgresql import db_manager
    from models.postgresql_models import User

    now = datetime.utcnow()

    try:
        with db_manager.get_session() as session:
            user = session.query(User).filter_by(telegram_id=telegram_id).first()

            if user:
                user.last_daily_reading = now
                logger.debug(
                    "Updated last_daily_reading for user %s to %s", telegram_id, now
                )
            else:
                session.add(User(telegram_id=telegram_id, last_daily_reading=now))
                logger.info(
                    "Created new user %s with last_daily_reading set to %s",
                    telegram_id,
                    now
                )
    except Exception as exc:
        logger.error(
            "Error updating last_daily_reading for user %s: %s", telegram_id, exc
        )


class DailyCardResult(TypedDict):
    card: CardData
    is_reversed: bool


def get_daily_card(telegram_id: int) -> Optional[DailyCardResult]:
    """
    Get a daily card for a user.

    Args:
        telegram_id: Telegram ID of the user

    Returns:
        DailyCardResult with card information and orientation or None if not available
    """
    try:
        # Check if the user can receive a daily card
        can_read_daily, time_until = check_daily_card_availability(telegram_id)
        if not can_read_daily:
            if time_until:
                logger.info(
                    "User %s already received their daily card, available again in %s",
                    telegram_id,
                    time_until
                )
            else:
                logger.info(f"User {telegram_id} already received their daily card")
            return None

        # Get a random card
        card, is_reversed = get_random_card()

        # Update the user's last_reading_date
        update_or_create_user_reading_date(telegram_id)

        logger.info(f"Daily card for user {telegram_id}: {card['name']}")

        return {
            "card": card,
            "is_reversed": is_reversed
        }

    except Exception as e:
        logger.error(f"Error getting daily card for user {telegram_id}: {e}")
        return None
