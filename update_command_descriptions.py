#!/usr/bin/env python3
"""
Скрипт для обновления описаний команд в DynamoDB.
"""
import logging
from dynamo_models import BotTextModel, init_dynamodb

# Настраиваем логирование
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)
logger = logging.getLogger(__name__)

def update_command_descriptions():
    """
    Обновляет описания команд в DynamoDB.
    """
    try:
        # Инициализируем DynamoDB
        init_dynamodb()
        
        # Описания команд
        commands = {
            "cmd_start": "Начать гадание и познакомиться с ботом 🔮",
            "cmd_help": "Получить помощь и инструкции по использованию ✨",
            "cmd_daily": "Получить ежедневную карту Таро для размышлений 🌙",
            "cmd_history": "История ваших предыдущих раскладов 📜"
        }
        
        # Обновляем или создаем описания команд
        for key, text in commands.items():
            try:
                # Проверяем, существует ли уже описание
                try:
                    existing_text = BotTextModel.get(key)
                    # Если описание существует, обновляем его
                    if existing_text.text != text:
                        existing_text.text = text
                        existing_text.save()
                        logger.info(f"Обновлено описание команды: {key}")
                except BotTextModel.DoesNotExist:
                    # Если описание не существует, создаем его
                    BotTextModel(
                        key=key,
                        text=text,
                        description=f"Описание команды {key}"
                    ).save()
                    logger.info(f"Создано описание команды: {key}")
            except Exception as e:
                logger.error(f"Ошибка при обновлении описания команды {key}: {e}")
        
        logger.info("Обновление описаний команд завершено")
    except Exception as e:
        logger.error(f"Ошибка при обновлении описаний команд: {e}")

if __name__ == "__main__":
    update_command_descriptions()