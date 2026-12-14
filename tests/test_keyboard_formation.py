"""
Скрипт для тестирования формирования клавиатуры с учетом видимости кнопок.
"""

import logging
from dynamo_buttons import get_button_text
from telegram import InlineKeyboardButton, InlineKeyboardMarkup
import pprint

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def simulate_keyboard_formation():
    """Симулирует формирование клавиатуры с учетом видимости кнопок."""
    
    logger.info("Симуляция формирования клавиатуры с учетом видимости кнопок")
    
    # Имитируем код из dynamo_handlers.py
    keyboard = []
    
    # Добавляем кнопку карты дня, если она видима
    daily_button_text = get_button_text("daily_button")
    if daily_button_text:
        keyboard.append([InlineKeyboardButton(daily_button_text, callback_data="daily")])
    
    # Добавляем кнопку индивидуального расклада
    custom_button_text = get_button_text("custom_button")
    if custom_button_text:
        keyboard.append([InlineKeyboardButton(custom_button_text, callback_data="custom")])
    
    # Создаем макет клавиатуры
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    # Проверяем, добавлены ли кнопки
    logger.info(f"Кнопка 'daily_button' добавлена: {daily_button_text != ''}")
    logger.info(f"Кнопка 'custom_button' добавлена: {custom_button_text != ''}")
    
    # Выводим результаты
    logger.info(f"Количество строк в клавиатуре: {len(keyboard)}")
    for i, row in enumerate(keyboard):
        for j, button in enumerate(row):
            logger.info(f"Кнопка [{i}][{j}]: {button.text} (callback_data: {button.callback_data})")
    
    return {
        "keyboard": [[btn.text for btn in row] for row in keyboard],
        "daily_button_visible": daily_button_text != '',
        "custom_button_visible": custom_button_text != '',
        "total_rows": len(keyboard)
    }

if __name__ == "__main__":
    result = simulate_keyboard_formation()
    print("\nРезультаты симуляции:")
    pprint.pprint(result)