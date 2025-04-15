#!/usr/bin/env python
"""
Скрипт для автоматической генерации недостающих текстов с помощью OpenAI.
Если текст не найден в базе данных, он генерируется с помощью OpenAI API,
добавляется в базу данных и сразу используется.
"""
import os
import logging
import json
import time
from typing import Dict, Any, Optional

import openai
from openai import OpenAI

from dynamo_models import BotTextModel, ButtonModel, init_dynamodb

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Настройка OpenAI API
openai_client = OpenAI(api_key=os.environ.get("OPENAI_API_KEY"))

def generate_text_with_openai(key: str, text_type: str = "bot_text", category: str = None) -> str:
    """
    Генерирует текст для бота с помощью OpenAI API.
    
    Args:
        key: Ключ текста
        text_type: Тип текста ("bot_text" или "button")
        category: Категория (для кнопок)
        
    Returns:
        str: Сгенерированный текст
    """
    try:
        # Формируем промпт в зависимости от типа текста
        if text_type == "bot_text":
            prompt = f"""
            Сгенерируй текст для Telegram-бота гадания на картах Таро для ключа '{key}'.
            Текст должен быть на русском языке, использовать эмодзи и иметь дружелюбный, немного мистический тон.
            Пиши неформально с использованием юмора и сарказма где уместно.
            
            Учитывай контекст: Telegram-бот помогает пользователям получать гадания на картах Таро с разными видами раскладов.
            
            Ключевые слова и их примерные значения:
            - Если ключ содержит "welcome": приветственное сообщение
            - Если ключ содержит "daily": связано с ежедневной картой Таро
            - Если ключ содержит "error": сообщение об ошибке
            - Если ключ содержит "help": справочное сообщение
            - Если ключ содержит "layout": связано с раскладами карт
            - Если ключ содержит "card": связано с картами Таро
            - Если ключ содержит "question": связано с вопросами для гадания
            - Если ключ содержит "three_card": связано с раскладом "Три карты"
            - Если ключ содержит "celtic_cross": связано с раскладом "Кельтский крест"
            - Если ключ содержит "complex": связано с комплексным раскладом
            - Если ключ содержит "advanced": связано с продвинутыми раскладами
            - Если ключ содержит "openai": связано с использованием OpenAI
            - Если ключ содержит "enhanced": улучшенная версия чего-либо
            
            Не упоминай в тексте сам ключ или технические детали. Ответь только текстом для пользователя.
            Длина текста должна быть соразмерна его назначению - не слишком длинная для кнопок, подробная для описаний.
            Не используй кавычки или форматирование в тексте.
            """
        else:  # button
            prompt = f"""
            Сгенерируй текст для кнопки Telegram-бота гадания на картах Таро с ID '{key}' и категорией '{category or "default"}'.
            Текст должен быть на русском языке, лаконичным (не более 25 символов) и содержать эмодзи в начале, где уместно.
            
            Учитывай контекст:
            - Если ID содержит "card": связано с картами Таро (используй 🔮 или 🎴)
            - Если ID содержит "three_card": кнопка для расклада "Три карты" (используй 🔮)
            - Если ID содержит "celtic_cross": кнопка для расклада "Кельтский крест" (используй 🔮)
            - Если ID содержит "cancel": кнопка отмены (используй ❌)
            - Если ID содержит "back": кнопка возврата (используй ↩️)
            - Если ID содержит "confirm": кнопка подтверждения (используй ✅)
            - Если ID содержит "daily": кнопка для карты дня (используй 🗓️ или 🌞)
            - Если ID содержит "yes": кнопка согласия (используй ✅)
            - Если ID содержит "no": кнопка отказа (используй ❌)
            
            Не упоминай в тексте сам ID или технические детали. Ответь только текстом для кнопки.
            """
        
        # Вызываем OpenAI API
        response = openai_client.chat.completions.create(
            model="gpt-4o",  # Новейшая модель OpenAI на момент 2025 года
            messages=[
                {"role": "system", "content": "Ты эксперт по созданию текстов для Telegram-ботов на русском языке."},
                {"role": "user", "content": prompt}
            ],
            max_tokens=500,
            temperature=0.7
        )
        
        # Получаем ответ и очищаем его от лишних пробелов и кавычек
        generated_text = response.choices[0].message.content.strip()
        generated_text = generated_text.replace('"', '').replace("'", "")
        
        # Если это кнопка, ограничиваем длину
        if text_type == "button" and len(generated_text) > 25:
            generated_text = generated_text[:25]
        
        logger.info(f"Сгенерирован текст для ключа '{key}': {generated_text[:30]}...")
        return generated_text
        
    except Exception as e:
        logger.error(f"Ошибка при генерации текста с OpenAI: {e}")
        # Возвращаем базовый текст в случае ошибки
        if text_type == "button":
            return f"🔮 {key.replace('_', ' ').title()}"
        else:
            return f"Текст для {key}"

def create_and_save_text(key: str, generated_text: str) -> BotTextModel:
    """
    Создает и сохраняет текст в базе данных.
    
    Args:
        key: Ключ текста
        generated_text: Сгенерированный текст
        
    Returns:
        BotTextModel: Созданная модель
    """
    try:
        description = f"Автоматически сгенерированный текст для ключа {key}"
        text_obj = BotTextModel.create_text(
            key=key,
            text=generated_text,
            description=description
        )
        logger.info(f"Текст '{key}' успешно создан и сохранен в базе данных")
        return text_obj
    except Exception as e:
        logger.error(f"Ошибка при сохранении текста '{key}': {e}")
        return None

def create_and_save_button(button_id: str, text: str, callback_data: str = None, 
                         category: str = "default") -> ButtonModel:
    """
    Создает и сохраняет кнопку в базе данных.
    
    Args:
        button_id: ID кнопки
        text: Текст кнопки
        callback_data: Данные обратного вызова
        category: Категория кнопки
        
    Returns:
        ButtonModel: Созданная модель
    """
    try:
        if not callback_data:
            # Если callback_data не указан, используем button_id с преобразованием
            callback_data = button_id.replace('_button', '_layout')
        
        description = f"Автоматически сгенерированная кнопка {button_id}"
        
        button = ButtonModel(
            button_id=button_id,
            text=text,
            callback_data=callback_data,
            category=category,
            description=description,
            is_visible=True
        )
        button.save()
        logger.info(f"Кнопка '{button_id}' успешно создана и сохранена в базе данных")
        return button
    except Exception as e:
        logger.error(f"Ошибка при сохранении кнопки '{button_id}': {e}")
        return None

def get_or_generate_text(key: str) -> str:
    """
    Получает текст из базы данных или генерирует его, если он отсутствует.
    
    Args:
        key: Ключ текста
        
    Returns:
        str: Полученный или сгенерированный текст
    """
    try:
        # Проверяем, существует ли текст в базе данных
        try:
            text_obj = BotTextModel.get(key)
            return text_obj.text
        except BotTextModel.DoesNotExist:
            # Если текст не найден, генерируем его
            logger.info(f"Текст с ключом '{key}' не найден, генерируем...")
            generated_text = generate_text_with_openai(key, "bot_text")
            
            # Сохраняем сгенерированный текст в базе данных
            created_text = create_and_save_text(key, generated_text)
            
            if created_text:
                return generated_text
            else:
                return f"Missing text: {key}"
    except Exception as e:
        logger.error(f"Ошибка при получении/генерации текста '{key}': {e}")
        return f"Error: {key}"

def get_or_generate_button_text(button_id: str, category: str = "default") -> str:
    """
    Получает текст кнопки из базы данных или генерирует его, если он отсутствует.
    
    Args:
        button_id: ID кнопки
        category: Категория кнопки
        
    Returns:
        str: Полученный или сгенерированный текст кнопки
    """
    try:
        # Проверяем, существует ли кнопка в базе данных
        try:
            button = ButtonModel.get(button_id)
            return button.text
        except ButtonModel.DoesNotExist:
            # Если кнопка не найдена, генерируем текст для нее
            logger.info(f"Кнопка с ID '{button_id}' не найдена, генерируем...")
            generated_text = generate_text_with_openai(button_id, "button", category)
            
            # Создаем callback_data из button_id (если нужно)
            callback_data = button_id.replace('_button', '_layout')
            
            # Сохраняем сгенерированную кнопку в базе данных
            created_button = create_and_save_button(
                button_id=button_id,
                text=generated_text,
                callback_data=callback_data,
                category=category
            )
            
            if created_button:
                return generated_text
            else:
                return f"Button error: {button_id}"
    except Exception as e:
        logger.error(f"Ошибка при получении/генерации кнопки '{button_id}': {e}")
        return f"Button error: {button_id}"

def add_essential_texts():
    """Добавляет или обновляет необходимые тексты."""
    # Список ключей текстов, которые должны быть в базе
    essential_texts = {
        'openaidailyenhanced': 'Усовершенствованное ежедневное чтение с использованием OpenAI. Полное описание карты и её значения в контексте дня с учетом перевернутого положения и дополнительными советами. 🔮✨',
        'btn_three_cards': '🔮 Расклад "Три карты"',
        'btn_celtic_cross': '🔮 Расклад "Кельтский крест"'
    }
    
    # Список кнопок, которые должны быть в базе
    essential_buttons = {
        'three_card_button': {
            'text': '🔮 Расклад "Три карты"',
            'callback_data': 'three_card_layout',
            'category': 'advanced_layouts'
        },
        'celtic_cross_button': {
            'text': '🔮 Расклад "Кельтский крест"',
            'callback_data': 'celtic_cross_layout',
            'category': 'advanced_layouts'
        }
    }
    
    # Добавляем тексты
    for key, text in essential_texts.items():
        try:
            try:
                text_obj = BotTextModel.get(key)
                # Если текст существует, обновляем его
                text_obj.text = text
                text_obj.save()
                logger.info(f"Текст '{key}' успешно обновлен")
            except BotTextModel.DoesNotExist:
                # Если текста нет, создаем его
                BotTextModel.create_text(
                    key=key,
                    text=text,
                    description=f"Основной текст для {key}"
                )
                logger.info(f"Текст '{key}' успешно создан")
        except Exception as e:
            logger.error(f"Ошибка при работе с текстом '{key}': {e}")
    
    # Добавляем кнопки
    for button_id, button_data in essential_buttons.items():
        try:
            try:
                button = ButtonModel.get(button_id)
                # Если кнопка существует, обновляем её
                button.text = button_data['text']
                button.callback_data = button_data['callback_data']
                button.category = button_data['category']
                button.save()
                logger.info(f"Кнопка '{button_id}' успешно обновлена")
            except ButtonModel.DoesNotExist:
                # Если кнопки нет, создаем её
                ButtonModel(
                    button_id=button_id,
                    text=button_data['text'],
                    callback_data=button_data['callback_data'],
                    category=button_data['category'],
                    description=f"Кнопка для {button_id}",
                    is_visible=True
                ).save()
                logger.info(f"Кнопка '{button_id}' успешно создана")
        except Exception as e:
            logger.error(f"Ошибка при работе с кнопкой '{button_id}': {e}")

if __name__ == "__main__":
    # Инициализируем базу данных, если необходимо
    init_dynamodb()
    
    # Добавляем основные тексты
    add_essential_texts()
    
    # Тестовый пример: генерация текста, если он отсутствует
    test_key = "openaidailyenhanced"
    text = get_or_generate_text(test_key)
    print(f"Полученный текст для '{test_key}': {text[:50]}...")
    
    # Тестовый пример: генерация текста кнопки, если она отсутствует
    test_button_id = "three_card_button"
    button_text = get_or_generate_button_text(test_button_id, "advanced_layouts")
    print(f"Полученный текст кнопки '{test_button_id}': {button_text}")