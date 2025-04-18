"""
Скрипт для миграции OpenAI промптов из кода в DynamoDB.
Переносит все хардкодированные промпты из gpt_handler.py в таблицу OpenAIPrompts.
"""
import logging
from dynamo_models import OpenAIPromptModel, init_dynamodb

# Настраиваем логирование
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Промпты для миграции
DEFAULT_PROMPTS = [
    {
        "prompt_id": "tarot_expert",
        "system_prompt": "Ты - профессиональный таролог, специализирующийся на гаданиях. "
                        "Твои ответы должны быть мистическими, но понятными. "
                        "Отвечай на русском языке. Не упоминай, что ты ИИ. "
                        "Представляйся как Валерия - опытный таролог. "
                        "Будь кратким и информативным.",
        "user_prompt_template": "{prompt}",
        "description": "Базовый системный промпт для всех запросов к таро-боту",
        "max_tokens": 500,
        "temperature": 0.7
    },
    {
        "prompt_id": "formulate_questions",
        "system_prompt": "Ты - профессиональный таролог, специализирующийся на гаданиях. "
                        "Твои ответы должны быть мистическими, но понятными. "
                        "Отвечай на русском языке. Не упоминай, что ты ИИ. "
                        "Представляйся как Валерия - опытный таролог. "
                        "Будь кратким и информативным.",
        "user_prompt_template": "На основе описания ситуации пользователя, сформулируй 3-5 глубоких аналитических вопросов, "
                              "которые помогут раскрыть различные аспекты ситуации (настоящее, прошлое, будущее, препятствия, советы).\n\n"
                              "Описание ситуации: {situation}\n\n"
                              "Пронумеруй вопросы (1, 2, 3...) и сделай их конкретными, глубокими и полезными для расклада Таро. "
                              "Можешь добавить эмодзи к каждому вопросу для большей выразительности.",
        "description": "Промпт для генерации аналитических вопросов на основе описания ситуации пользователя",
        "max_tokens": 400,
        "temperature": 0.7
    },
    {
        "prompt_id": "interpret_reading",
        "system_prompt": "Ты - профессиональный таролог, специализирующийся на гаданиях. "
                        "Твои ответы должны быть мистическими, но понятными. "
                        "Отвечай на русском языке. Не упоминай, что ты ИИ. "
                        "Представляйся как Валерия - опытный таролог. "
                        "Будь кратким и информативным.",
        "user_prompt_template": "Интерпретируй следующий расклад Таро:\n{cards_context}\n"
                              "{question_context}"
                              "Дай мистическую, но информативную интерпретацию расклада в целом.",
        "description": "Промпт для интерпретации полного расклада Таро",
        "max_tokens": 700,
        "temperature": 0.7
    },
    {
        "prompt_id": "enhance_card_meaning",
        "system_prompt": "Ты - профессиональный таролог, специализирующийся на гаданиях. "
                        "Твои ответы должны быть мистическими, но понятными. "
                        "Отвечай на русском языке. Не упоминай, что ты ИИ. "
                        "Представляйся как Валерия - опытный таролог. "
                        "Будь кратким и информативным.",
        "user_prompt_template": "Карта Таро: {card_name} в {position} положении.\n"
                              "Базовое значение: {original_meaning}\n\n"
                              "Дай более глубокое и персонализированное толкование этой карты. "
                              "Добавь несколько конкретных советов, основанных на энергии этой карты.",
        "description": "Промпт для расширенного толкования одной карты Таро",
        "max_tokens": 350,
        "temperature": 0.7
    },
    {
        "prompt_id": "daily_card_interpretation",
        "system_prompt": "Ты - профессиональный таролог, специализирующийся на гаданиях. "
                        "Твои ответы должны быть мистическими, но понятными. "
                        "Отвечай на русском языке. Не упоминай, что ты ИИ. "
                        "Представляйся как Валерия - опытный таролог. "
                        "Будь кратким и информативным.",
        "user_prompt_template": "Дай толкование карты дня: {card_name} в {position} положении.\n"
                              "Базовое значение: {original_meaning}\n\n"
                              "Опиши, как эта энергия может проявиться сегодня, и дай совет на день, "
                              "связанный с энергией этой карты. Будь конкретным, но мистическим.",
        "description": "Промпт для толкования карты дня",
        "max_tokens": 300,
        "temperature": 0.7
    }
]

def migrate_prompts():
    """
    Мигрирует промпты из DEFAULT_PROMPTS в DynamoDB.
    """
    try:
        # Инициализируем DynamoDB
        init_dynamodb()

        # Проверяем существующие промпты
        existing_prompts = set()
        for prompt in OpenAIPromptModel.scan():
            existing_prompts.add(prompt.prompt_id)

        # Мигрируем промпты
        migrated_count = 0
        for prompt_data in DEFAULT_PROMPTS:
            prompt_id = prompt_data["prompt_id"]

            if prompt_id in existing_prompts:
                logger.info(f"Промпт '{prompt_id}' уже существует, обновляем...")

                # Обновляем существующий промпт
                success = OpenAIPromptModel.update_prompt(
                    prompt_id=prompt_id,
                    system_prompt=prompt_data["system_prompt"],
                    user_prompt_template=prompt_data["user_prompt_template"],
                    description=prompt_data["description"],
                    max_tokens=prompt_data["max_tokens"],
                    temperature=prompt_data["temperature"]
                )

                if success:
                    logger.info(f"Промпт '{prompt_id}' успешно обновлен")
                    migrated_count += 1
                else:
                    logger.error(f"Ошибка при обновлении промпта '{prompt_id}'")
            else:
                logger.info(f"Создаем новый промпт '{prompt_id}'...")

                # Создаем новый промпт
                new_prompt = OpenAIPromptModel.create_prompt(
                    prompt_id=prompt_id,
                    system_prompt=prompt_data["system_prompt"],
                    user_prompt_template=prompt_data["user_prompt_template"],
                    description=prompt_data["description"],
                    max_tokens=prompt_data["max_tokens"],
                    temperature=prompt_data["temperature"]
                )

                if new_prompt:
                    logger.info(f"Промпт '{prompt_id}' успешно создан")
                    migrated_count += 1
                else:
                    logger.error(f"Ошибка при создании промпта '{prompt_id}'")

        logger.info(f"Миграция промптов завершена. Обработано промптов: {migrated_count}")

    except Exception as e:
        logger.error(f"Ошибка при миграции промптов: {e}")

if __name__ == "__main__":
    migrate_prompts()
