#!/usr/bin/env python3
"""
Script to check if the help_text entry exists in the BotTexts table.
"""
import logging

# Import models from the project
from dynamo_models import BotTextModel

# Setup logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

def check_help_text():
    """Check if the help_text entry exists in the BotTexts table."""
    try:
        # Try to get the help_text entry
        help_text = BotTextModel.get("help_text")
        
        # If we get here, the entry exists
        logger.info("help_text entry found in the BotTexts table")
        logger.info(f"Description: {help_text.description}")
        logger.info(f"Text: {help_text.text[:100]}...")  # Show first 100 characters
        
        return True
    except BotTextModel.DoesNotExist:
        # If the entry doesn't exist
        logger.error("help_text entry NOT found in the BotTexts table")
        return False
    except Exception as e:
        # If there's another error
        logger.error(f"Error checking for help_text: {e}")
        return False

if __name__ == "__main__":
    check_help_text()