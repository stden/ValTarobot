"""
Обработка запросов к OpenAI GPT для генерации ответов в боте.
Использует промпты, хранящиеся в DynamoDB.
"""

import logging
import os
from typing import Dict, Any, Optional

import openai

# OpenAI Response Caching
try:
    import sys
    sys.path.insert(0, '/tmp')
    from universal_openai_cache import get_cached_openai_response, save_openai_response
    CACHE_AVAILABLE = True
except ImportError:
    CACHE_AVAILABLE = False

from dynamo_bot_texts import get_text
from dynamo_models import OpenAIPromptModel

# Инициализация API OpenAI
openai.api_key = os.environ.get("OPENAI_API_KEY")

logger = logging.getLogger(__name__)

def get_prompt_from_db(prompt_id: str) -> Optional[Dict[str, Any]]:
    try:
        return OpenAIPromptModel.get_prompt(prompt_id)
    except Exception as e:
        logger.error(f"Ошибка при получении промпта '{prompt_id}' из DynamoDB: {e}")
        return None

def generate_response(prompt, prompt_id="tarot_expert", context=None, max_tokens=None, temperature=None, **kwargs):
    """
    Генерирует ответ с использованием GPT-4o.

    Args:
        prompt: Текст запроса
        prompt_id: ID промпта в DynamoDB
        context: Дополнительный контекст для улучшения ответа
        max_tokens: Максимальное количество токенов в ответе (если None, берется из промпта)
        temperature: Температура генерации (если None, берется из промпта)
        **kwargs: Дополнительные параметры для форматирования шаблона промпта

    Returns:
        str: Текст ответа от GPT
    """
    try:
        # Получаем промпт из DynamoDB
        db_prompt = get_prompt_from_db(prompt_id)

        if db_prompt is None:
            # Если промпт не найден, используем стандартные настройки
            logger.warning(f"Промпт '{prompt_id}' не найден в DynamoDB, используем дефолтные настройки")
            system_content = "Ты - профессиональный таролог, специализирующийся на гаданиях. " \
                           "Твои ответы должны быть мистическими, но понятными. " \
                           "Отвечай на русском языке. Не упоминай, что ты ИИ. " \
                           "Представляйся как Валерия - опытный таролог. " \
                           "Будь кратким и информативным."
            prompt_max_tokens = max_tokens or 500
            prompt_temperature = temperature or 0.7
            user_prompt = prompt
        else:
            system_content = db_prompt["system_prompt"]
            prompt_max_tokens = max_tokens or db_prompt["max_tokens"]
            prompt_temperature = temperature or db_prompt["temperature"]

            # Если промпт из базы данных имеет шаблон, форматируем его с помощью переданных kwargs
            if kwargs and "{" in db_prompt["user_prompt_template"]:
                try:
                    user_prompt = db_prompt["user_prompt_template"].format(**kwargs)
                except KeyError as e:
                    logger.error(f"Отсутствует ключ для форматирования промпта: {e}")
                    user_prompt = prompt
            else:
                user_prompt = prompt

        messages = [{
            "role": "system",
            "content": system_content
        }]

        # Добавляем системную инструкцию

        # Добавляем контекст, если он есть
        if context:
            messages.append({"role": "user", "content": context})
            messages.append({"role": "assistant", "content": "Я поняла ваш вопрос. Сейчас расскажу о картах."})

        # Добавляем основной запрос
        messages.append({"role": "user", "content": user_prompt})

        # Try cache first
        if CACHE_AVAILABLE:
            cached = get_cached_openai_response(
                model="gpt-5-2025-08-07",
                messages=messages,
                db=5,  # DB 5 for ValTarobot
                max_tokens=prompt_max_tokens,
                temperature=prompt_temperature
            )
            if cached:
                # Return cached content
                if isinstance(cached, dict) and 'choices' in cached:
                    return cached['choices'][0]['message']['content']
                elif isinstance(cached, str):
                    return cached

        # Добавляем таймаут для запроса к OpenAI
        response = openai.chat.completions.create(
            model="gpt-5-2025-08-07",  # GPT-5-nano released Aug 7, 2025 - fastest and cheapest GPT-5 variant
            messages=messages,
            max_tokens=prompt_max_tokens,
            temperature=prompt_temperature,
            timeout=30  # Добавляем таймаут в 30 секунд
        )

        result = response.choices[0].message.content

        # Save to cache
        if CACHE_AVAILABLE:
            # Cache tarot readings for 1 hour (they're quite stable for same cards)
            save_openai_response(
                model="gpt-5-2025-08-07",
                messages=messages,
                response=result,
                ttl=3600,  # 1 hour
                db=5,
                max_tokens=prompt_max_tokens,
                temperature=prompt_temperature
            )

        return result
    except openai.APITimeoutError as e:
        logger.error(f"Таймаут при запросе к OpenAI: {str(e)}")
        return get_text("openai_timeout_error", default="Извините, запрос занял слишком много времени. Пожалуйста, попробуйте еще раз.")
    except openai.APIConnectionError as e:
        logger.error(f"Ошибка соединения с OpenAI: {str(e)}")
        return get_text("openai_connection_error", default="Извините, возникла проблема с подключением к сервису. Пожалуйста, попробуйте позже.")
    except Exception as e:
        logger.error(f"Ошибка при запросе к OpenAI: {str(e)}")
        # В случае ошибки возвращаем сообщение из базы данных
        return get_text("openai_error")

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

        # Получаем шаблон промпта из DynamoDB
        db_prompt = get_prompt_from_db("interpret_reading")

        if db_prompt is None:
            # Если промпт не найден, используем хардкодированный вариант
            prompt = f"Интерпретируй следующий расклад Таро:\n{cards_context}"
            if question:
                prompt += f"\nВопрос пользователя: {question}"
            prompt += "\nДай мистическую, но информативную интерпретацию расклада в целом."
        else:
            # Используем шаблон из DynamoDB
            question_context = f"Вопрос пользователя: {question}\n" if question else ""
            prompt = db_prompt["user_prompt_template"].format(
                cards_context=cards_context,
                question_context=question_context
            )

        # Запрашиваем интерпретацию
        return generate_response(prompt, prompt_id="interpret_reading")
    except Exception as e:
        logger.error(f"Ошибка при интерпретации расклада: {str(e)}")
        return get_text("openai_reading_error")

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

        # Получаем шаблон промпта из DynamoDB
        db_prompt = get_prompt_from_db("enhance_card_meaning")

        if db_prompt is None:
            # Если промпт не найден, используем хардкодированный вариант
            prompt = (
                f"Карта Таро: {card_name} в {position} положении.\n"
                f"Базовое значение: {original_meaning}\n\n"
                f"Дай более глубокое и персонализированное толкование этой карты. "
                f"Добавь несколько конкретных советов, основанных на энергии этой карты."
            )
        else:
            # Используем шаблон из DynamoDB
            prompt = db_prompt["user_prompt_template"].format(
                card_name=card_name,
                position=position,
                original_meaning=original_meaning
            )

        # Запрашиваем расширенное толкование
        return generate_response(prompt, prompt_id="enhance_card_meaning")
    except Exception as e:
        logger.error(f"Ошибка при улучшении значения карты: {str(e)}")
        return original_meaning  # В случае ошибки возвращаем оригинальное значение

def interpret_daily_card(card_name, is_reversed, original_meaning):
    """
    Интерпретирует карту дня с использованием GPT.

    Args:
        card_name: Название карты
        is_reversed: Перевернута ли карта
        original_meaning: Оригинальное значение карты

    Returns:
        str: Интерпретация карты дня
    """
    try:
        position = "перевернутом" if is_reversed else "прямом"

        # Получаем шаблон промпта из DynamoDB
        db_prompt = get_prompt_from_db("daily_card_interpretation")

        if db_prompt is None:
            # Если промпт не найден, используем шаблон для обычного улучшения карты
            return enhance_card_meaning(card_name, is_reversed, original_meaning)
        else:
            # Используем шаблон из DynamoDB
            prompt = db_prompt["user_prompt_template"].format(
                card_name=card_name,
                position=position,
                original_meaning=original_meaning
            )

        # Запрашиваем интерпретацию карты дня
        return generate_response(prompt, prompt_id="daily_card_interpretation")
    except Exception as e:
        logger.error(f"Ошибка при интерпретации карты дня: {str(e)}")
        return original_meaning  # В случае ошибки возвращаем оригинальное значение

async def get_tarot_reading(prompt):
    """
    Асинхронная функция для получения интерпретации расклада Таро от OpenAI.

    Args:
        prompt: Текст запроса для интерпретации расклада

    Returns:
        str: Текст интерпретации расклада
    """
    try:
        # Получаем шаблон промпта из DynamoDB
        db_prompt = get_prompt_from_db("advanced_reading")

        if db_prompt is None:
            # Если промпт не найден, используем сам переданный промпт
            logger.warning("Промпт 'advanced_reading' не найден в DynamoDB, используем переданный промпт")
            system_content = "Ты - профессиональный таролог с многолетним опытом интерпретации сложных раскладов Таро. "\
                            "Твои ответы должны быть глубокими, проницательными и полезными. "\
                            "Отвечай на русском языке. Не упоминай, что ты ИИ. "\
                            "Представляйся как Валерия - опытный таролог с даром ясновидения. "\
                            "Используй эмодзи и красивое форматирование для лучшего восприятия."
        else:
            system_content = db_prompt["system_prompt"]
            # Если у нас есть шаблон, мы можем обернуть переданный промпт
            if "user_prompt_template" in db_prompt and "{prompt}" in db_prompt["user_prompt_template"]:
                prompt = db_prompt["user_prompt_template"].format(prompt=prompt)

        messages = [
            {"role": "system", "content": system_content},
            {"role": "user", "content": prompt}
        ]

        # Выполняем запрос к API OpenAI с таймаутом
        response = openai.chat.completions.create(
            model="gpt-5-2025-08-07",  # GPT-5-nano released Aug 7, 2025 - fastest and cheapest GPT-5 variant
            messages=messages,
            max_tokens=2000,  # Увеличиваем максимальное количество токенов для подробной интерпретации
            temperature=0.7,
            timeout=30  # Добавляем таймаут в 30 секунд
        )

        # Возвращаем текст ответа
        return response.choices[0].message.content
    except openai.APITimeoutError as e:
        logger.error(f"Таймаут при запросе к OpenAI: {str(e)}")
        return get_text("openai_timeout_error", default="Извините, запрос занял слишком много времени. Пожалуйста, попробуйте еще раз.")
    except openai.APIConnectionError as e:
        logger.error(f"Ошибка соединения с OpenAI: {str(e)}")
        return get_text("openai_connection_error", default="Извините, возникла проблема с подключением к сервису. Пожалуйста, попробуйте позже.")
    except Exception as e:
        logger.error(f"Ошибка при получении интерпретации расклада Таро: {str(e)}")
        return get_text("openai_advanced_reading_error", default="Произошла ошибка при интерпретации расклада. Пожалуйста, попробуйте позже.")
