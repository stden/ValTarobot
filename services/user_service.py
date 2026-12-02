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
from exceptions import NotFoundError, DatabaseError, ValidationError
from error_handler import handle_exceptions, log_error

# Setup logging
logger = logging.getLogger(__name__)

@handle_exceptions(operation_name="Register user", default_value=False)
def register_user(
    telegram_id: int,
    username: Optional[str] = None,
    first_name: Optional[str] = None,
    last_name: Optional[str] = None,
    display_name: Optional[str] = None,
    gender: Optional[str] = None
) -> bool:
    """
    Register a user in the database or update an existing user.

    Args:
        telegram_id: The Telegram ID of the user
        username: The username of the user (optional)
        first_name: The first name of the user (optional)
        last_name: The last name of the user (optional)
        display_name: The display name of the user (optional)
        gender: The gender of the user (optional)

    Returns:
        bool: True if registration was successful, False otherwise

    Raises:
        ValidationError: If the provided data is invalid
        DatabaseError: If there is a database error
    """
    # Validate input
    if telegram_id <= 0:
        raise ValidationError(f"Invalid telegram_id: {telegram_id}. Must be a positive integer.")

    if gender is not None and gender not in ["male", "female"]:
        raise ValidationError(
            f"Invalid gender: {gender}. Must be 'male' or 'female'",
            details={"valid_genders": ["male", "female"]}
        )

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
        # Convert database-specific exceptions to our custom exceptions
        raise DatabaseError(f"Error saving user {telegram_id}", details={"original_error": str(e)})

@handle_exceptions(operation_name="Get user", default_value=None)
def get_user(telegram_id: int) -> Optional[Dict[str, Any]]:
    """
    Get a user from the database.

    Args:
        telegram_id: The Telegram ID of the user

    Returns:
        Optional[Dict[str, Any]]: The user data, or None if not found

    Raises:
        NotFoundError: If the user is not found
        DatabaseError: If there is a database error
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
        raise NotFoundError(f"User with ID {telegram_id} not found")

@handle_exceptions(operation_name="Update user", default_value=False)
def update_user(telegram_id: int, **kwargs) -> bool:
    """
    Update a user in the database.

    Args:
        telegram_id: The Telegram ID of the user
        **kwargs: The properties to update

    Returns:
        bool: True if the update was successful, False otherwise

    Raises:
        NotFoundError: If the user is not found
        ValidationError: If the provided properties are invalid
        DatabaseError: If there is a database error
    """
    try:
        user = UserModel.get(telegram_id)

        # Validate properties
        invalid_props = []
        for key in kwargs:
            if not hasattr(user, key):
                invalid_props.append(key)

        if invalid_props:
            raise ValidationError(
                f"Invalid properties for user: {', '.join(invalid_props)}",
                details={"invalid_properties": invalid_props}
            )

        # Update user properties
        for key, value in kwargs.items():
            setattr(user, key, value)

        user.save()
        logger.info(f"Updated user {telegram_id}")
        return True
    except UserModel.DoesNotExist:
        raise NotFoundError(f"User with ID {telegram_id} not found")

@handle_exceptions(operation_name="Complete onboarding", default_value=False)
def complete_onboarding(telegram_id: int, display_name: str, gender: str) -> bool:
    """
    Complete the onboarding process for a user.

    Args:
        telegram_id: The Telegram ID of the user
        display_name: The display name of the user
        gender: The gender of the user

    Returns:
        bool: True if the onboarding was completed successfully, False otherwise

    Raises:
        NotFoundError: If the user is not found
        ValidationError: If the provided data is invalid
        DatabaseError: If there is a database error
    """
    # Validate input
    if not display_name:
        raise ValidationError("Display name cannot be empty")

    if gender not in ["male", "female"]:
        raise ValidationError(
            f"Invalid gender: {gender}. Must be 'male' or 'female'",
            details={"valid_genders": ["male", "female"]}
        )

    try:
        user = UserModel.get(telegram_id)
        user.display_name = display_name
        user.gender = gender
        user.onboarding_completed = True
        user.save()
        logger.info(f"Completed onboarding for user {telegram_id}")
        return True
    except UserModel.DoesNotExist:
        raise NotFoundError(f"User with ID {telegram_id} not found")

@handle_exceptions(operation_name="Check onboarding status", default_value=False)
def is_onboarding_completed(telegram_id: int) -> bool:
    """
    Check if a user has completed the onboarding process.

    Args:
        telegram_id: The Telegram ID of the user

    Returns:
        bool: True if the user has completed onboarding, False otherwise

    Raises:
        NotFoundError: If the user is not found
        DatabaseError: If there is a database error
    """
    try:
        user = UserModel.get(telegram_id)
        return user.onboarding_completed
    except UserModel.DoesNotExist:
        # For this function, we'll treat a missing user as not having completed onboarding
        # rather than raising an exception
        logger.warning(f"User {telegram_id} not found, treating as onboarding not completed")
        return False
