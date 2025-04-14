#!/usr/bin/env python3
"""
Скрипт для обновления текстов бота, добавляя юмор, эмоджи и более эмоциональное содержание.
"""

import logging
import os
import json
from dynamo_bot_texts import get_all_texts, update_text, create_text
from gpt_handler import generate_response

# Настройка логирования
logging.basicConfig(level=logging.INFO, 
                    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def add_humor_to_texts():
    """Добавляет юмор и эмоции в тексты бота с помощью OpenAI."""
    
    # Получаем все существующие тексты
    current_texts = get_all_texts()
    
    # Тексты для комплексного расклада
    complex_texts = {
        "complex_welcome": "Добро пожаловать в комплексный расклад! Здесь я задам аналитические вопросы, " +
                         "основанные на вашей ситуации, и выполню расклад для каждого вопроса. " +
                         "Опишите ситуацию, которую хотите проанализировать:",
        
        "complex_refining": "Я сформулировала {num_questions} вопроса для анализа вашей ситуации. " +
                          "Вы можете скорректировать их или оставить как есть:\n\n{questions}\n\n" +
                          "Нажмите 'Продолжить' или отправьте свои уточнения.",
        
        "complex_drawing": "Отлично! Сейчас я разложу карты для каждого вопроса. " +
                         "Это займет несколько секунд...",
        
        "complex_interpretation": "Вот результаты комплексного расклада:\n\n{interpretation}\n\n" +
                                "Если у вас есть вопросы по толкованию, не стесняйтесь спрашивать!",
        
        "complex_cancel": "Комплексный расклад отменен. Если захотите попробовать снова, " +
                        "используйте команду /complex."
    }
    
    # Обновляем существующие тексты
    updated_count = 0
    created_count = 0
    
    # Сначала добавляем новые тексты для комплексного расклада
    for key, text in complex_texts.items():
        if key not in current_texts:
            # Нужно создать новый текст с юмором
            try:
                humor_text = add_humor_to_text(text)
                create_text(key, humor_text, f"Текст для комплексного расклада: {key}")
                logger.info(f"Создан новый текст с юмором для ключа: {key}")
                created_count += 1
            except Exception as e:
                logger.error(f"Ошибка при создании текста для {key}: {e}")
                # Создаем оригинальный текст без юмора в случае ошибки
                create_text(key, text, f"Текст для комплексного расклада: {key}")
    
    # Затем обновляем существующие тексты, если они не содержат эмоджи
    for key, text in current_texts.items():
        # Пропускаем тексты, которые уже содержат эмоджи
        if any(emoji in text for emoji in ['😊', '🔮', '✨', '🌟', '💫', '🧙‍♀️', '🧠']):
            logger.info(f"Текст {key} уже содержит эмоджи, пропускаем")
            continue
            
        try:
            # Добавляем юмор и эмоджи
            humor_text = add_humor_to_text(text)
            if humor_text != text:
                update_text(key, humor_text)
                logger.info(f"Обновлен текст с юмором для ключа: {key}")
                updated_count += 1
        except Exception as e:
            logger.error(f"Ошибка при обновлении текста для {key}: {e}")
    
    logger.info(f"Всего создано {created_count} новых текстов с юмором")
    logger.info(f"Всего обновлено {updated_count} существующих текстов")

def add_humor_to_text(text):
    """
    Добавляет юмор и эмоджи к тексту с помощью GPT.
    
    Args:
        text: Исходный текст
        
    Returns:
        str: Текст с добавленным юмором и эмоджи
    """
    prompt = f"""
Сделай следующий текст более эмоциональным, добавь юмор и подходящие эмоджи.
Сохрани общий смысл, но добавь изюминку. Не переборщи с эмоджи, 1-3 достаточно.
Сохрани исходную длину текста, не делай его значительно длиннее.

Текст: {text}
"""
    
    try:
        result = generate_response(prompt, prompt_id="add_humor_to_text")
        return result.strip()
    except Exception as e:
        logger.error(f"Ошибка при добавлении юмора к тексту: {e}")
        return text  # Возвращаем исходный текст в случае ошибки

if __name__ == "__main__":
    logger.info("Запуск обновления текстов с добавлением юмора")
    add_humor_to_texts()
    logger.info("Обновление текстов завершено")