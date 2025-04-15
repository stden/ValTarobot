#!/usr/bin/env python3
"""
Скрипт для обновления описаний команд бота.
Добавляет новые команды и их описания в базу данных.
"""

import logging
from dynamo_bot_texts import get_text, update_text, create_text

# Настройка логирования
logging.basicConfig(level=logging.INFO, 
                    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def update_command_descriptions():
    """Обновляет описания команд бота в базе данных."""
    
    # Описания команд
    commands = {
        "cmd_start": "🔮 Начать гадание на картах Таро",
        "cmd_help": "ℹ️ Получить справку по использованию бота",
        "cmd_daily": "🌟 Получить карту дня с толкованием",
        "cmd_history": "📜 Посмотреть историю ваших раскладов",
        "cmd_complex": "🧠 Комплексный расклад с аналитическими вопросами"
    }
    
    # Обновляем описания команд
    for key, text in commands.items():
        # Проверяем, существует ли текст
        existing_text = get_text(key, default=None)
        
        try:
            if existing_text is None:
                # Если текст не существует, создаем новый
                logger.info(f"Создание нового текста для ключа: {key}")
                create_text(key, text, f"Описание команды /{key.replace('cmd_', '')}")
            elif key == "cmd_complex" and existing_text != text:
                # Для новой команды комплексного расклада обновляем описание
                logger.info(f"Обновление описания команды: {key}")
                update_text(key, text)
            else:
                logger.info(f"Описание команды {key} уже существует, пропускаем")
        except Exception as e:
            logger.error(f"Ошибка при работе с ключом {key}: {e}")
            # Если произошла ошибка при обновлении, пробуем создать текст
            if key == "cmd_complex":
                try:
                    logger.info(f"Попытка создания текста для ключа: {key}")
                    create_text(key, text, f"Описание команды /{key.replace('cmd_', '')}")
                except Exception as e2:
                    logger.error(f"Не удалось создать текст для ключа {key}: {e2}")

if __name__ == "__main__":
    logger.info("Запуск обновления описаний команд бота")
    update_command_descriptions()
    logger.info("Обновление описаний команд завершено")