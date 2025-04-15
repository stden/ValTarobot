#!/usr/bin/env python3
"""
Скрипт для добавления недостающих текстов для раскладов (threecardheader и cardmeaningformat).
Эти тексты необходимы для корректного отображения трехкарточного расклада.
"""
import logging
import os
import sys
from typing import Dict, List

# Настройка логирования
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Импортируем модели базы данных
from dynamo_models import BotTextModel

def add_texts():
    """Добавляет или обновляет тексты для трехкарточного расклада."""
    texts = {
        "threecardheader": "# 🔮 Расклад на прошлое, настоящее и будущее 🔮\n\nЭтот расклад показывает ключевые аспекты вашего прошлого, текущего положения и возможного будущего.\n\n",
        "cardmeaningformat": "**{meaning}**\n\n"
    }
    
    # Словарь для хранения успешно добавленных текстов
    added_texts = {}
    
    # Добавляем каждый текст в базу данных
    for key, text in texts.items():
        try:
            # Проверяем, существует ли уже такой текст
            try:
                existing_text = BotTextModel.get(key)
                logger.info(f"Текст '{key}' уже существует, обновляем...")
                
                # Обновляем текст
                existing_text.text = text
                existing_text.save()
                added_texts[key] = "обновлен"
                
            except BotTextModel.DoesNotExist:
                # Текст не существует, создаем новый
                logger.info(f"Текст '{key}' не существует, создаем...")
                
                # Создаем описание для текста
                description = None
                if key == "threecardheader":
                    description = "Заголовок для трехкарточного расклада"
                elif key == "cardmeaningformat":
                    description = "Формат для отображения значения карты в раскладе"
                
                # Создаем новый текст
                BotTextModel.create_text(
                    key=key,
                    text=text,
                    description=description
                )
                added_texts[key] = "добавлен"
                
        except Exception as e:
            logger.error(f"Ошибка при добавлении текста '{key}': {e}")
    
    # Выводим итоги
    if added_texts:
        logger.info("Результаты добавления текстов:")
        for key, status in added_texts.items():
            logger.info(f"- '{key}': {status}")
    else:
        logger.warning("Не удалось добавить ни одного текста")
    
    return added_texts

def main():
    """Основная функция скрипта."""
    logger.info("Начало добавления недостающих текстов для раскладов...")
    
    # Запускаем функцию добавления текстов
    added_texts = add_texts()
    
    # Проверяем результаты
    if added_texts:
        logger.info(f"Успешно добавлено/обновлено {len(added_texts)} текстов")
    else:
        logger.error("Не удалось добавить тексты")
    
    logger.info("Завершение добавления недостающих текстов для раскладов")

if __name__ == "__main__":
    main()