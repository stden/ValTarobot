"""
OpenAI prompt model for DynamoDB.

This module contains the OpenAIPromptModel class for OpenAI prompts.
"""
from datetime import datetime
from typing import Any

from models.base import (
    DYNAMODB_HOST,
    REGION,
    TABLE_PREFIX,
    Model,
    NumberAttribute,
    UnicodeAttribute,
    UTCDateTimeAttribute,
    logger,
)


class OpenAIPromptModel(Model):
    """Модель для хранения промптов OpenAI."""

    class Meta:
        table_name = f"{TABLE_PREFIX}OpenAIPrompts"
        region = REGION
        host = DYNAMODB_HOST
        create_table = False  # Отключаем автоматическое создание таблицы

    prompt_id = UnicodeAttribute(hash_key=True)
    system_prompt = UnicodeAttribute(null=True)
    user_prompt_template = UnicodeAttribute()
    description = UnicodeAttribute(null=True)
    max_tokens = NumberAttribute(default=500)
    temperature = NumberAttribute(default=0.7)
    created_at = UTCDateTimeAttribute(default=datetime.now)
    updated_at = UTCDateTimeAttribute(default=datetime.now)

    @classmethod
    def get_prompt(cls, prompt_id: str) -> dict[str, Any] | None:
        """Получить промпт по ID."""
        try:
            prompt = cls.get(prompt_id)
            return {
                'prompt_id': prompt.prompt_id,
                'system_prompt': prompt.system_prompt,
                'user_prompt_template': prompt.user_prompt_template,
                'max_tokens': prompt.max_tokens,
                'temperature': prompt.temperature
            }
        except cls.DoesNotExist:
            logger.warning(f"Промпт с ID '{prompt_id}' не найден")
            return None
        except Exception as e:
            logger.error(f"Ошибка при получении промпта '{prompt_id}': {e}")
            return None

    @classmethod
    def get_all_prompts(cls) -> list[dict[str, Any]]:
        """Получить все промпты."""
        try:
            all_prompts = []
            for prompt in cls.scan():
                all_prompts.append({
                    'prompt_id': prompt.prompt_id,
                    'system_prompt': prompt.system_prompt,
                    'user_prompt_template': prompt.user_prompt_template,
                    'description': prompt.description,
                    'max_tokens': prompt.max_tokens,
                    'temperature': prompt.temperature
                })
            return all_prompts
        except Exception as e:
            logger.error(f"Ошибка при получении всех промптов: {e}")
            return []

    @classmethod
    def update_prompt(cls, prompt_id: str, **kwargs) -> bool:
        """Обновить промпт."""
        try:
            prompt = cls.get(prompt_id)

            # Обновляем все переданные поля
            for key, value in kwargs.items():
                if hasattr(prompt, key):
                    setattr(prompt, key, value)

            # Обновляем дату изменения
            prompt.updated_at = datetime.now()
            prompt.save()
            return True
        except cls.DoesNotExist:
            logger.warning(f"Промпт с ID '{prompt_id}' не найден при обновлении")
            return False
        except Exception as e:
            logger.error(f"Ошибка при обновлении промпта '{prompt_id}': {e}")
            return False

    @classmethod
    def create_prompt(cls, prompt_id: str, user_prompt_template: str,
                      system_prompt: str = None, description: str = None,
                      max_tokens: int = 500, temperature: float = 0.7) -> 'OpenAIPromptModel':
        """Создать новый промпт."""
        try:
            prompt = cls(
                prompt_id=prompt_id,
                system_prompt=system_prompt,
                user_prompt_template=user_prompt_template,
                description=description,
                max_tokens=max_tokens,
                temperature=temperature,
                created_at=datetime.now(),
                updated_at=datetime.now()
            )
            prompt.save()
            return prompt
        except Exception as e:
            logger.error(f"Ошибка при создании промпта '{prompt_id}': {e}")
            return None
