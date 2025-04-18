"""
Service for user management operations.
This service handles all operations related to users, including:
- Registering users
- Getting user information
- Updating user properties
"""
import logging
from typing import Optional, Dict, Any, Tuple

from dynamo_models import UserModel

# Setup logging
logger = logging.getLogger(__name__)

def register_user(
    telegram_id: int,
    username: Optional[str] = None,
    first_name: Optional[str] = None,
    last_name: Optional[str] = None,
    display_name: Optional[str] = None,
    gender: Optional[str] = None
) -> bool:
    """
    Register a user in the database.
    
    Args:
        telegram_id: The Telegram ID of the user
        username: The username of the user (optional)
        first_name: The first name of the user (optional)
        last_name: The last name of the user (optional)
        display_name: The display name of the user (optional)
        gender: The gender of the user (optional)
        
    Returns:
        bool: True if registration was successful, False otherwise
    """
    try:
        # Try to get the user first
        try:
            user = UserModel.get(telegram_id)
            
            # Update user properties if they exist
            if username and user.username != username:
                user.username = username
            if first_name and user.first_name != first_name:
                user.first_name = first_name
            if last_name and user.last_name != last_name:
                user.last_name = last_name
            if display_name and user.display_name != display_name:
                user.display_name = display_name
            if gender and user.gender != gender:
                user.gender = gender
                
            user.save()
            logger.info(f"Updated user {telegram_id}")
            return True
        except UserModel.DoesNotExist:
            # Create a new user
            user = UserModel(
                telegram_id=telegram_id,
                username=username,
                first_name=first_name,
                last_name=last_name,
                display_name=display_name,
                gender=gender
            )
            user.save()
            logger.info(f"Created new user {telegram_id}")
            return True
    except Exception as e:
        logger.error(f"Error registering user {telegram_id}: {e}")
        return False

def get_user(telegram_id: int) -> Optional[Dict[str, Any]]:
    """
    Get a user from the database.
    
    Args:
        telegram_id: The Telegram ID of the user
        
    Returns:
        Optional[Dict[str, Any]]: The user data, or None if not found
    """
    try:
        user = UserModel.get(telegram_id)
        return {
            'telegram_id': user.telegram_id,
            'username': user.username,
            'first_name': user.first_name,
            'last_name': user.last_name,
            'created_at': user.created_at,
            'last_reading_date': user.last_reading_date,
            'display_name': user.display_name,
            'gender': user.gender,
            'onboarding_completed': user.onboarding_completed
        }
    except UserModel.DoesNotExist:
        logger.warning(f"User {telegram_id} not found")
        return None
    except Exception as e:
        logger.error(f"Error getting user {telegram_id}: {e}")
        return None

def update_user(telegram_id: int, **kwargs) -> bool:
    """
    Update a user in the database.
    
    Args:
        telegram_id: The Telegram ID of the user
        **kwargs: The properties to update
        
    Returns:
        bool: True if the update was successful, False otherwise
    """
    try:
        user = UserModel.get(telegram_id)
        
        # Update user properties
        for key, value in kwargs.items():
            if hasattr(user, key):
                setattr(user, key, value)
                
        user.save()
        logger.info(f"Updated user {telegram_id}")
        return True
    except UserModel.DoesNotExist:
        logger.warning(f"User {telegram_id} not found")
        return False
    except Exception as e:
        logger.error(f"Error updating user {telegram_id}: {e}")
        return False

def complete_onboarding(telegram_id: int, display_name: str, gender: str) -> bool:
    """
    Complete the onboarding process for a user.
    
    Args:
        telegram_id: The Telegram ID of the user
        display_name: The display name of the user
        gender: The gender of the user
        
    Returns:
        bool: True if the onboarding was completed successfully, False otherwise
    """
    try:
        user = UserModel.get(telegram_id)
        user.display_name = display_name
        user.gender = gender
        user.onboarding_completed = True
        user.save()
        logger.info(f"Completed onboarding for user {telegram_id}")
        return True
    except UserModel.DoesNotExist:
        logger.warning(f"User {telegram_id} not found")
        return False
    except Exception as e:
        logger.error(f"Error completing onboarding for user {telegram_id}: {e}")
        return False

def is_onboarding_completed(telegram_id: int) -> bool:
    """
    Check if a user has completed the onboarding process.
    
    Args:
        telegram_id: The Telegram ID of the user
        
    Returns:
        bool: True if the user has completed onboarding, False otherwise
    """
    try:
        user = UserModel.get(telegram_id)
        return user.onboarding_completed
    except UserModel.DoesNotExist:
        logger.warning(f"User {telegram_id} not found")
        return False
    except Exception as e:
        logger.error(f"Error checking onboarding status for user {telegram_id}: {e}")
        return False