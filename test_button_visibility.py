"""
Скрипт для тестирования видимости кнопок.
"""

import logging
from dynamo_buttons import get_button_text
import pprint

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def test_button_visibility():
    """Тестирует функционал видимости кнопок."""
    
    # Тестируем видимую кнопку (custom_button)
    custom_button_text = get_button_text("custom_button")
    logger.info(f"Текст custom_button: '{custom_button_text}'")
    
    # Тестируем скрытую кнопку (daily_button)
    daily_button_text = get_button_text("daily_button")
    logger.info(f"Текст daily_button: '{daily_button_text}'")
    
    # Тестируем с отключенной проверкой видимости
    daily_button_text_force = get_button_text("daily_button", check_visibility=False)
    logger.info(f"Текст daily_button (игнорируя видимость): '{daily_button_text_force}'")
    
    return {
        "custom_button": custom_button_text,
        "daily_button": daily_button_text,
        "daily_button_force": daily_button_text_force
    }
    
if __name__ == "__main__":
    result = test_button_visibility()
    print("\nРезультаты теста:")
    pprint.pprint(result)