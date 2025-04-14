"""
Модуль для обработки запросов к OpenAI GPT для генерации ответов в боте.
"""

import os
import logging
import openai
from db import get_db_session
from bot_texts import get_text

# Инициализация API OpenAI
openai.api_key = os.environ.get("OPENAI_API_KEY")

logger = logging.getLogger(__name__)

def generate_response(prompt, context=None, max_tokens=500):
    """
    Генерирует ответ с использованием GPT-4.
    
    Args:
        prompt: Текст запроса
        context: Дополнительный контекст для улучшения ответа
        max_tokens: Максимальное количество токенов в ответе
        
    Returns:
        str: Текст ответа от GPT
    """
    try:
        messages = []
        
        # Добавляем системную инструкцию
        messages.append({
            "role": "system", 
            "content": "Ты - профессиональный таролог, специализирующийся на гаданиях. "
                      "Твои ответы должны быть мистическими, но понятными. "
                      "Отвечай на русском языке. Не упоминай, что ты ИИ. "
                      "Представляйся как Валерия - опытный таролог. "
                      "Будь кратким и информативным."
        })
        
        # Добавляем контекст, если он есть
        if context:
            messages.append({"role": "user", "content": context})
            messages.append({"role": "assistant", "content": "Я поняла ваш вопрос. Сейчас расскажу о картах."})
        
        # Добавляем основной запрос
        messages.append({"role": "user", "content": prompt})
        
        response = openai.chat.completions.create(
            model="gpt-4o",  # используем самую новую модель
            messages=messages,
            max_tokens=max_tokens,
            temperature=0.7
        )
        
        return response.choices[0].message.content
    except Exception as e:
        logger.error(f"Ошибка при запросе к OpenAI: {str(e)}")
        
        # В случае ошибки возвращаем сообщение из базы данных
        with get_db_session() as session:
            return get_text(session, "openai_error")

def interpret_tarot_reading(cards_info, question=None):
    """
    Интерпретирует расклад Таро с использованием GPT.
    
    Args:
        cards_info: Список информации о картах в раскладе
        question: Вопрос пользователя (если есть)
        
    Returns:
        str: Интерпретация расклада
    """
    try:
        # Создаем контекст с информацией о картах
        cards_context = "\n".join([
            f"Карта {i+1}: {card['name']} - {card['position']} - {'перевернута' if card['reversed'] else 'прямая'}"
            for i, card in enumerate(cards_info)
        ])
        
        # Формируем запрос для GPT
        prompt = f"Интерпретируй следующий расклад Таро:\n{cards_context}"
        
        if question:
            prompt += f"\nВопрос пользователя: {question}"
        
        prompt += "\nДай мистическую, но информативную интерпретацию расклада в целом."
        
        # Запрашиваем интерпретацию
        return generate_response(prompt, max_tokens=700)
    except Exception as e:
        logger.error(f"Ошибка при интерпретации расклада: {str(e)}")
        with get_db_session() as session:
            return get_text(session, "openai_reading_error")

def enhance_card_meaning(card_name, is_reversed, original_meaning):
    """
    Улучшает описание значения карты с помощью GPT.
    
    Args:
        card_name: Название карты
        is_reversed: Перевернута ли карта
        original_meaning: Оригинальное значение карты
        
    Returns:
        str: Расширенное описание значения карты
    """
    try:
        position = "перевернутом" if is_reversed else "прямом"
        prompt = (
            f"Карта Таро: {card_name} в {position} положении.\n"
            f"Базовое значение: {original_meaning}\n\n"
            f"Дай более глубокое и персонализированное толкование этой карты. "
            f"Добавь несколько конкретных советов, основанных на энергии этой карты."
        )
        
        return generate_response(prompt, max_tokens=350)
    except Exception as e:
        logger.error(f"Ошибка при улучшении значения карты: {str(e)}")
        return original_meaning  # В случае ошибки возвращаем оригинальное значение