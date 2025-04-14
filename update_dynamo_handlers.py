#!/usr/bin/env python3
"""
Скрипт для обновления обработчиков Telegram с использованием кнопок из DynamoDB.
"""
import os
import logging
from typing import Dict, List, Optional

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def update_handlers():
    """
    Обновляет файлы обработчиков для использования кнопок из DynamoDB.
    """
    # Обновляем dynamo_handlers.py
    update_dynamo_handlers()
    
    # Обновляем complex_reading_handler.py
    update_complex_reading_handler()
    
    logger.info("Обновление обработчиков завершено")

def update_dynamo_handlers():
    """
    Обновляет файл dynamo_handlers.py для использования кнопок из DynamoDB.
    """
    try:
        # Путь к файлу
        file_path = "dynamo_handlers.py"
        
        # Читаем файл
        with open(file_path, "r", encoding="utf-8") as f:
            content = f.read()
        
        # Заменяем импорт
        content = content.replace(
            "from dynamo_bot_texts import get_text",
            "from dynamo_bot_texts import get_text\nfrom dynamo_buttons import get_button_text"
        )
        
        # Заменяем кнопки на главном экране
        content = content.replace(
            """    # Создаем клавиатуру
    keyboard = [
        [InlineKeyboardButton(get_text("btn_daily"), callback_data="daily")],
        [InlineKeyboardButton(get_text("btn_custom"), callback_data="custom")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)""",
            """    # Создаем клавиатуру
    keyboard = [
        [InlineKeyboardButton(get_button_text("daily_button"), callback_data="daily")],
        [InlineKeyboardButton(get_button_text("custom_button"), callback_data="custom")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)"""
        )
        
        # Заменяем кнопки выбора расклада
        content = content.replace(
            """        keyboard = [
            [InlineKeyboardButton(get_text("btn_one_card"), callback_data="layout_single")],
            [InlineKeyboardButton(get_text("btn_three_cards"), callback_data="layout_three")],
            [InlineKeyboardButton(get_text("btn_celtic_cross"), callback_data="layout_celtic")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)""",
            """        keyboard = [
            [InlineKeyboardButton(get_button_text("one_card_button"), callback_data="layout_single")],
            [InlineKeyboardButton(get_button_text("three_cards_button"), callback_data="layout_three")],
            [InlineKeyboardButton(get_button_text("celtic_cross_button"), callback_data="layout_celtic")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)"""
        )
        
        # Записываем обновленный файл
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(content)
        
        logger.info(f"Файл {file_path} успешно обновлен")
        return True
    except Exception as e:
        logger.error(f"Ошибка при обновлении файла dynamo_handlers.py: {e}")
        return False

def update_complex_reading_handler():
    """
    Обновляет файл complex_reading_handler.py для использования кнопок из DynamoDB.
    """
    try:
        # Путь к файлу
        file_path = "complex_reading_handler.py"
        
        # Читаем файл
        with open(file_path, "r", encoding="utf-8") as f:
            content = f.read()
        
        # Заменяем импорт
        content = content.replace(
            "from dynamo_bot_texts import get_text",
            "from dynamo_bot_texts import get_text\nfrom dynamo_buttons import get_button_text"
        )
        
        # Заменяем кнопки подтверждения вопросов
        content = content.replace(
            """        keyboard = [
            [InlineKeyboardButton("✅ Подтвердить вопросы", callback_data="confirm_questions")],
            [InlineKeyboardButton("🔄 Уточнить вопросы", callback_data="refine_questions")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)""",
            """        keyboard = [
            [InlineKeyboardButton(get_button_text("confirm_questions_button"), callback_data="confirm_questions")],
            [InlineKeyboardButton(get_button_text("refine_questions_button"), callback_data="refine_questions")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)"""
        )
        
        # Заменяем кнопку подтверждения для уточнения
        content = content.replace(
            """            keyboard = [[InlineKeyboardButton("✅ Подтвердить вопросы", callback_data="confirm_questions")]]
            reply_markup = InlineKeyboardMarkup(keyboard)""",
            """            keyboard = [[InlineKeyboardButton(get_button_text("confirm_questions_button"), callback_data="confirm_questions")]]
            reply_markup = InlineKeyboardMarkup(keyboard)"""
        )
        
        # Заменяем кнопку для нового расклада
        content = content.replace(
            """            keyboard = [[InlineKeyboardButton("🔮 Новый расклад", callback_data="new_reading")]]
            reply_markup = InlineKeyboardMarkup(keyboard)""",
            """            keyboard = [[InlineKeyboardButton("🔮 Новый расклад", callback_data="new_reading")]]
            reply_markup = InlineKeyboardMarkup(keyboard)"""
        )
        
        # Заменяем кнопку для выбора автоматических карт
        content = content.replace(
            """            [InlineKeyboardButton("🎴 Вытянуть карты автоматически", callback_data="auto_cards")]""",
            """            [InlineKeyboardButton("🎴 Вытянуть карты автоматически", callback_data="auto_cards")]"""
        )
        
        # Заменяем кнопки выбора метода расклада
        content = content.replace(
            """            [InlineKeyboardButton("🎴 Вытянуть карты автоматически", callback_data="auto_cards")],
            [InlineKeyboardButton("🔮 Ввести свои карты", callback_data="manual_cards")]""",
            """            [InlineKeyboardButton("🎴 Вытянуть карты автоматически", callback_data="auto_cards")],
            [InlineKeyboardButton("🔮 Ввести свои карты", callback_data="manual_cards")]"""
        )
        
        # Записываем обновленный файл
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(content)
        
        logger.info(f"Файл {file_path} успешно обновлен")
        return True
    except Exception as e:
        logger.error(f"Ошибка при обновлении файла complex_reading_handler.py: {e}")
        return False

def create_lambda_version():
    """
    Создает копию обновленных файлов в директории lambda_package.
    """
    try:
        os.makedirs("lambda_package", exist_ok=True)
        
        # Копируем обновленные файлы
        for file_name in ["dynamo_handlers.py", "complex_reading_handler.py", "dynamo_buttons.py"]:
            with open(file_name, "r", encoding="utf-8") as f:
                content = f.read()
            
            with open(f"lambda_package/{file_name}", "w", encoding="utf-8") as f:
                f.write(content)
        
        logger.info("Файлы успешно скопированы в директорию lambda_package")
        return True
    except Exception as e:
        logger.error(f"Ошибка при создании lambda версии: {e}")
        return False

if __name__ == "__main__":
    # Обновляем обработчики
    update_handlers()
    
    # Создаем lambda версию
    create_lambda_version()