"""
Скрипт для добавления текста для команды /advanced.
"""
import logging
from dynamo_models import BotTextModel, init_dynamodb

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def add_advanced_command_text():
    """Добавляет текст для команды /advanced."""
    try:
        # Инициализируем DynamoDB
        init_dynamodb()
        
        # Текст для команды /advanced
        cmd_advanced_text = """🌟 *Продвинутые расклады Таро* 🌟

Привет! Я могу сделать для тебя особенные, глубокие расклады карт Таро. 
Выбери один из доступных вариантов:

1️⃣ *Расклад на три карты* - классический расклад "Прошлое-Настоящее-Будущее"
2️⃣ *Кельтский крест* - подробный расклад из 10 карт для глубокого анализа
3️⃣ *Комплексный анализ* - особый расклад для самых важных вопросов

✨ Эти расклады требуют особой концентрации, поэтому сформулируй свой вопрос максимально четко!
"""
        
        # Проверяем, существует ли уже такой текст
        try:
            existing_text = BotTextModel.get('cmd_advanced')
            # Если текст существует, обновляем его
            existing_text.text = cmd_advanced_text
            existing_text.save()
            logger.info("Текст для команды /advanced успешно обновлен")
        except BotTextModel.DoesNotExist:
            # Если текста нет, создаем новый
            BotTextModel(
                key='cmd_advanced',
                text=cmd_advanced_text,
                description='Текст для команды /advanced (продвинутые расклады)'
            ).save()
            logger.info("Текст для команды /advanced успешно добавлен")
            
        return True
    except Exception as e:
        logger.error(f"Ошибка при добавлении текста для команды /advanced: {e}")
        return False

if __name__ == "__main__":
    add_advanced_command_text()