"""
Script for testing button visibility.
"""

import logging
import pprint

from dynamo_buttons import get_button_text

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def test_button_visibility():
    """Tests the button visibility functionality."""

    # Test a visible button (custom_button)
    custom_button_text = get_button_text("custom_button")
    logger.info(f"custom_button text: '{custom_button_text}'")

    # Test a hidden button (daily_button)
    daily_button_text = get_button_text("daily_button")
    logger.info(f"daily_button text: '{daily_button_text}'")

    # Test with visibility check disabled
    daily_button_text_force = get_button_text("daily_button", check_visibility=False)
    logger.info(f"daily_button text (ignoring visibility): '{daily_button_text_force}'")

    return {
        "custom_button": custom_button_text,
        "daily_button": daily_button_text,
        "daily_button_force": daily_button_text_force
    }

if __name__ == "__main__":
    result = test_button_visibility()
    print("\nTest results:")
    pprint.pprint(result)
