"""
Module for working with Telegram bot buttons stored in DynamoDB.

All buttons are stored in DynamoDB and can be modified through
the administrative interface.
"""
import logging
from typing import Dict, List, Any

from dynamo_models import ButtonModel, init_dynamodb

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def load_default_buttons() -> Dict[str, Dict[str, Any]]:
    """
    Load default buttons from bot texts.

    This function creates a dictionary of default buttons using text keys from the bot texts.
    Each button has text, category, description, and visibility settings.

    Returns:
        Dict[str, Dict[str, Any]]: Dictionary with default button configurations
    """
    from dynamo_bot_texts import get_all_texts

    # Get all bot texts
    all_texts = get_all_texts()

    # Create a dictionary with buttons from texts
    default_buttons = {}

    # Mapping button IDs to corresponding text keys
    button_text_map = {
        "daily_button": "btn_daily",
        "custom_button": "btn_custom",
        "one_card_button": "btn_one_card",
        "three_cards_button": "btn_three_cards",
        "celtic_cross_button": "btn_celtic_cross",
        "yes_button": "yes_button",
        "no_button": "no_button",
        "cancel_button": "cancel_button",
        "back_button": "back_button",
        "confirm_questions_button": "✅ Подтвердить вопросы",
        "refine_questions_button": "🔄 Уточнить вопросы"
    }

    # Callback data mapping for buttons
    callback_data_map = {
        "daily_button": "daily",
        "custom_button": "custom",
        "one_card_button": "one_card",
        "three_cards_button": "three_cards",
        "celtic_cross_button": "celtic_cross",
        "yes_button": "yes",
        "no_button": "no",
        "cancel_button": "cancel",
        "back_button": "back",
        "confirm_questions_button": "confirm_questions",
        "refine_questions_button": "refine_questions"
    }

    # Categories for buttons
    category_map = {
        "daily_button": "main_menu",
        "custom_button": "main_menu",
        "one_card_button": "reading_type",
        "three_cards_button": "reading_type",
        "celtic_cross_button": "reading_type",
        "yes_button": "confirmation",
        "no_button": "confirmation",
        "cancel_button": "navigation",
        "back_button": "navigation",
        "confirm_questions_button": "complex_reading",
        "refine_questions_button": "complex_reading"
    }

    # Descriptions for buttons
    description_map = {
        "daily_button": "Button for getting the card of the day",
        "custom_button": "Button for selecting a custom reading",
        "one_card_button": "Button for selecting a one-card reading",
        "three_cards_button": "Button for selecting a three-card reading",
        "celtic_cross_button": "Button for selecting a Celtic Cross reading",
        "yes_button": "Confirmation button",
        "no_button": "Rejection button",
        "cancel_button": "Cancel button",
        "back_button": "Back button",
        "confirm_questions_button": "Button to confirm questions in a complex reading",
        "refine_questions_button": "Button to refine questions in a complex reading"
    }

    # Create an entry for each button
    for button_id, text_key in button_text_map.items():
        button_text = all_texts.get(text_key, f"Missing text: {text_key}")

        # For special complex reading buttons, use direct text
        if button_id in ["confirm_questions_button", "refine_questions_button"]:
            button_text = text_key

        default_buttons[button_id] = {
            "text": button_text,
            "category": category_map.get(button_id, "default"),
            "description": description_map.get(button_id),
            "is_visible": True  # All buttons are visible by default
        }

    logger.info(f"Prepared data for {len(default_buttons)} buttons")
    return default_buttons

def populate_buttons() -> bool:
    """
    Populate DynamoDB with default buttons.

    This function checks if the buttons table exists, initializes it if necessary,
    and populates it with default buttons from the load_default_buttons function.

    Returns:
        bool: True if successful, False otherwise
    """
    # Check if the table exists, if not - initialize DynamoDB
    if not ButtonModel.exists():
        init_dynamodb()

    # Get default buttons
    default_buttons = load_default_buttons()

    count = 0
    # For each default button
    for button_id, button_data in default_buttons.items():
        try:
            # Check if the button exists in the database
            try:
                ButtonModel.get(button_id)
                # If the button exists, do nothing
            except ButtonModel.DoesNotExist:
                # If the button doesn't exist, add it
                ButtonModel.create_button(
                    button_id=button_id,
                    text=button_data["text"],
                    url=button_data.get("url"),
                    category=button_data.get("category", "default"),
                    description=button_data.get("description"),
                    is_visible=True  # All buttons are visible by default
                )
                count += 1
        except Exception as e:
            logger.error(f"Error adding button {button_id}: {e}")

    if count > 0:
        logger.info(f"Buttons successfully added to the database: {count} new buttons")
    return count > 0

def get_button_text(button_id: str, check_visibility: bool = True) -> str:
    """
    Get button text from DynamoDB by ID.

    This function retrieves the text of a button from the database.
    If check_visibility is True, it will return an empty string for invisible buttons.

    Args:
        button_id: Button ID
        check_visibility: If True, checks the button visibility flag

    Returns:
        str: Button text or an empty string if the button is not visible
    """
    try:
        # Check if the table exists
        if not ButtonModel.exists():
            populate_buttons()

        # Try to get the button
        try:
            button = ButtonModel.get(button_id)

            # Check visibility if necessary
            if check_visibility and not button.is_visible:
                logger.info(f"Button {button_id} is not visible, returning empty string")
                return ""

            return button.text
        except ButtonModel.DoesNotExist:
            logger.warning(f"Button with ID '{button_id}' not found")
            return f"Button not found: {button_id}"
    except Exception as e:
        logger.error(f"Error getting button text {button_id}: {e}")
        return f"Button error: {button_id}"

def get_buttons_by_category(category: str, only_visible: bool = False) -> List[Dict[str, Any]]:
    """
    Get all buttons from the specified category.

    This function retrieves buttons from the database that belong to the specified category.
    If only_visible is True, it will return only visible buttons.

    Args:
        category: Button category
        only_visible: If True, returns only visible buttons

    Returns:
        List[Dict[str, Any]]: List of button dictionaries
    """
    try:
        # Check if the table exists
        if not ButtonModel.exists():
            populate_buttons()

        # Get buttons
        buttons = ButtonModel.get_buttons_by_category(category, only_visible=only_visible)
        return [
            {
                "button_id": button.button_id,
                "text": button.text,
                "url": button.url,
                "category": button.category,
                "is_visible": button.is_visible
            }
            for button in buttons
        ]
    except Exception as e:
        logger.error(f"Error getting buttons for category {category}: {e}")
        return []

def get_all_buttons() -> List[Dict[str, Any]]:
    """
    Get all buttons from DynamoDB.

    This function retrieves all buttons from the database, regardless of their category
    or visibility status.

    Returns:
        List[Dict[str, Any]]: List of all button dictionaries
    """
    try:
        # Check if the table exists
        if not ButtonModel.exists():
            populate_buttons()

        # Get all buttons
        return ButtonModel.get_all_buttons()
    except Exception as e:
        logger.error(f"Error getting all buttons: {e}")
        return []

def get_visible_buttons() -> List[Dict[str, Any]]:
    """
    Get only visible buttons from DynamoDB.

    This function retrieves only buttons that have the is_visible flag set to True.

    Returns:
        List[Dict[str, Any]]: List of visible button dictionaries
    """
    try:
        # Check if the table exists
        if not ButtonModel.exists():
            populate_buttons()

        # Get only visible buttons
        return ButtonModel.get_visible_buttons()
    except Exception as e:
        logger.error(f"Error getting visible buttons: {e}")
        return []

def update_button(button_id: str, **kwargs) -> bool:
    """
    Update a button in DynamoDB.

    This function updates the specified button with the provided field values.
    Any fields not specified in kwargs will remain unchanged.

    Args:
        button_id: Button ID
        **kwargs: Fields to update (text, url, category, description, is_visible)

    Returns:
        bool: True if the update was successful, False otherwise
    """
    try:
        # Check if the table exists
        if not ButtonModel.exists():
            populate_buttons()

        # Update the button
        return ButtonModel.update_button(button_id, **kwargs)
    except Exception as e:
        logger.error(f"Error updating button {button_id}: {e}")
        return False

def create_button(button_id: str, text: str, 
                 url: str = None, category: str = "default", 
                 description: str = None, is_visible: bool = True) -> bool:
    """
    Create a new button in DynamoDB.

    This function creates a new button with the specified parameters.
    If a button with the same ID already exists, it will not be overwritten.

    Args:
        button_id: Unique button identifier
        text: Button text
        url: URL for the button (optional)
        category: Button category (default: "default")
        description: Button description (optional)
        is_visible: Button visibility flag (default: True)

    Returns:
        bool: True if creation was successful, False otherwise
    """
    try:
        # Check if the table exists
        if not ButtonModel.exists():
            populate_buttons()

        # Create the button
        button = ButtonModel.create_button(
            button_id=button_id,
            text=text,
            url=url,
            category=category,
            description=description,
            is_visible=is_visible
        )
        return button is not None
    except Exception as e:
        logger.error(f"Error creating button {button_id}: {e}")
        return False
