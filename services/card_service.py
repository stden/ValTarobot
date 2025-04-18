"""
Service for Tarot card operations.
This service handles all operations related to Tarot cards, including:
- Getting a daily card for a user
- Getting a random card
- Getting a card by ID
"""
import logging
from typing import Dict, Tuple, Optional, List, Any
from datetime import datetime, timedelta, timezone

from dynamo_models import UserModel, CardModel
from dynamo_tarot_data import get_random_card as get_random_card_data

# Setup logging
logger = logging.getLogger(__name__)

def get_random_card() -> Tuple[Dict[str, Any], bool]:
    """
    Get a random Tarot card.
    
    Returns:
        Tuple[Dict, bool]: A tuple containing the card data and whether it's reversed
    """
    return get_random_card_data()

def get_card_by_id(card_id: int) -> Optional[Dict[str, Any]]:
    """
    Get a Tarot card by ID.
    
    Args:
        card_id: The ID of the card to get
        
    Returns:
        Optional[Dict]: The card data, or None if not found
    """
    try:
        card = CardModel.get_card_by_id(card_id)
        if card:
            return {
                'id': card.id,
                'name': card.name,
                'description': card.description,
                'upright_meaning': card.upright_meaning,
                'reversed_meaning': card.reversed_meaning,
                'image_url': card.image_url
            }
        return None
    except Exception as e:
        logger.error(f"Error getting card by ID {card_id}: {e}")
        return None

def get_daily_card(user_id: int) -> Optional[Dict[str, Any]]:
    """
    Get a daily card for a user.
    
    Args:
        user_id: The Telegram ID of the user
        
    Returns:
        Optional[Dict]: A dictionary containing the card data and whether it's reversed,
                       or None if the user has already received a card today
    """
    try:
        # Get the user from the database
        user_model = UserModel.get(user_id)
        
        # Check if the user can get a daily card
        if user_model.can_read_daily:
            # Get a random card
            card_data, is_reversed = get_random_card()
            
            # Update the user's last reading date
            user_model.last_reading_date = datetime.now(timezone.utc)
            user_model.save()
            
            return {
                'card': card_data,
                'is_reversed': is_reversed
            }
        
        return None
    except Exception as e:
        logger.error(f"Error getting daily card for user {user_id}: {e}")
        # In case of error, still give the user a card
        card_data, is_reversed = get_random_card()
        return {
            'card': card_data,
            'is_reversed': is_reversed
        }

def check_daily_card_availability(user_id: int) -> Tuple[bool, Optional[str]]:
    """
    Check if a user can get a daily card.
    
    Args:
        user_id: The Telegram ID of the user
        
    Returns:
        Tuple[bool, Optional[str]]: A tuple containing whether the user can get a daily card
                                   and the time until the next card is available (if applicable)
    """
    try:
        user_model = UserModel.get(user_id)
        last_reading_date = user_model.last_reading_date
        
        # If the user has never received a card, they can get one
        if not last_reading_date:
            return True, None
        
        # Calculate time until next reading
        now = datetime.now(timezone.utc)
        if last_reading_date.tzinfo is None:
            last_reading_date = last_reading_date.replace(tzinfo=timezone.utc)
        
        next_available = (last_reading_date + timedelta(days=1))
        time_remaining = next_available - now
        
        # If time has passed, user can get a new card
        if time_remaining.total_seconds() <= 0:
            return True, None
        
        # Otherwise, return the time until the next card
        hours, remainder = divmod(time_remaining.total_seconds(), 3600)
        minutes, seconds = divmod(remainder, 60)
        time_until = f"{int(hours)}h {int(minutes)}m"
        
        return False, time_until
    except Exception as e:
        logger.error(f"Error checking daily card availability for user {user_id}: {e}")
        # In case of error, allow the user to get a card
        return True, None