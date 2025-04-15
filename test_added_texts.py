#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Скрипт для проверки добавленных текстов для кельтского креста.
"""

import logging
from dynamo_models import BotTextModel

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Ключи для проверки
KEYS_TO_CHECK = [
    "celtic_cross_header",
    "celtic_cross_note",
    "celtic_cross_footer",
    "celtic_position_1",
    "celtic_position_2",
    "layout_celtic",
    "preparing_reading"
]

def check_texts():
    """Проверяет добавленные тексты."""
    for key in KEYS_TO_CHECK:
        try:
            # Получаем текст из базы
            text = BotTextModel.get_text(key)
            
            # Проверяем, что текст не является сообщением об ошибке
            if text.startswith("Missing text:"):
                logger.error(f"Текст '{key}' не найден в базе")
            else:
                logger.info(f"✅ Текст '{key}' найден: {text[:40]}...")
        except Exception as e:
            logger.error(f"Ошибка при получении текста '{key}': {e}")

if __name__ == "__main__":
    logger.info("Проверка добавленных текстов")
    check_texts()
    logger.info("Проверка завершена")