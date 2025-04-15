#!/usr/bin/env python3
"""
Скрипт для добавления команды /complex и текстов для комплексного расклада 
непосредственно в базу данных DynamoDB.
"""

import logging
from dynamo_bot_texts import create_text, get_text
from dynamo_models import BotTextModel

# Настройка логирования
logging.basicConfig(level=logging.INFO, 
                    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def add_complex_command():
    """Добавляет команду /complex и тексты для комплексного расклада в базу данных."""
    
    # Описание команды комплексного расклада
    cmd_complex_text = "🧠 Комплексный расклад с аналитическими вопросами"
    
    # Тексты для комплексного расклада
    complex_texts = {
        "cmd_complex": cmd_complex_text,
        "complex_welcome": "🔮 Добро пожаловать в комплексный расклад! Здесь я задам аналитические вопросы, " +
                         "основанные на вашей ситуации, и выполню расклад для каждого вопроса. " +
                         "Опишите ситуацию, которую хотите проанализировать:",
        
        "complex_refining": "✨ Я сформулировала {num_questions} вопроса для анализа вашей ситуации. " +
                          "Вы можете скорректировать их или оставить как есть:\n\n{questions}\n\n" +
                          "Нажмите 'Продолжить' или отправьте свои уточнения.",
        
        "complex_drawing": "🧙‍♀️ Отлично! Сейчас я разложу карты для каждого вопроса. " +
                         "Это займет несколько секунд...",
        
        "complex_interpretation": "💫 Вот результаты комплексного расклада:\n\n{interpretation}\n\n" +
                                "Если у вас есть вопросы по толкованию, не стесняйтесь спрашивать!",
        
        "complex_cancel": "❌ Комплексный расклад отменен. Если захотите попробовать снова, " +
                        "используйте команду /complex."
    }
    
    # Добавляем все тексты в базу данных
    for key, text in complex_texts.items():
        try:
            # Сначала проверяем, существует ли уже этот текст
            existing_text = get_text(key, default=None)
            
            if existing_text is None:
                # Создаем новую запись, если текст не существует
                description = (
                    "Описание команды /complex" if key == "cmd_complex" 
                    else f"Текст для комплексного расклада: {key}"
                )
                
                # Создаем запись напрямую через модель, с принудительной перезаписью
                # Сперва проверяем, существует ли запись, даже если get_text вернул None
                try:
                    existing_record = BotTextModel.get(key)
                    # Если запись найдена, обновляем текст
                    existing_record.text = text
                    if not existing_record.description:
                        existing_record.description = description
                    existing_record.save()
                    logger.info(f"Обновлен текст с ключом '{key}'")
                except BotTextModel.DoesNotExist:
                    # Создаем новую запись
                    bot_text = BotTextModel(
                        key=key,
                        text=text,
                        description=description
                    )
                    bot_text.save()
                    logger.info(f"Создан новый текст с ключом '{key}'")
            else:
                logger.info(f"Текст с ключом '{key}' уже существует")
        
        except Exception as e:
            logger.error(f"Ошибка при создании текста с ключом '{key}': {e}")

if __name__ == "__main__":
    logger.info("Запуск процесса добавления текстов для комплексного расклада")
    add_complex_command()
    logger.info("Процесс добавления текстов для комплексного расклада завершен")