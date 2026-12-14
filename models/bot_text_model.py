"""
Модель текстов бота для DynamoDB.

Этот модуль содержит класс BotTextModel для сообщений текстов бота.
"""
import os
from models.base import (
    Model, UnicodeAttribute, logger, log_tg,
    REGION, DYNAMODB_HOST, TABLE_PREFIX
)

# Импортируем функцию для генерации текста через OpenAI
# Используем условный импорт, чтобы избежать циклических зависимостей
def import_generate_response():
    from scripts.gpt_handler import generate_response
    return generate_response


class BotTextModel(Model):
    """ Тексты бота """
    class Meta:
        table_name = f"{TABLE_PREFIX}BotTexts"
        region = REGION
        host = DYNAMODB_HOST
        create_table = True

    key = UnicodeAttribute(hash_key=True)
    text = UnicodeAttribute()
    description = UnicodeAttribute(null=True)

    @classmethod
    def get_text(cls, key: str, **kwargs) -> str:
        """Получить текст по ключу и отформатировать его."""
        try:
            text_obj = cls.get(key)
            return text_obj.text.format(**kwargs) if kwargs else text_obj.text
        except cls.DoesNotExist:
            logger.warning(f"Текст с ключом '{key}' не найден")
            return f"Отсутствует текст: {key}"
        except KeyError as e:
            logger.error(f"Ошибка форматирования текста '{key}': отсутствует ключ {e}")
            return f"Ошибка форматирования в тексте: {key}"
        except Exception as e:
            logger.error(f"Ошибка при получении текста '{key}': {e}")
            return f"Ошибка: {key}"

    @classmethod
    def get_all_texts(cls) -> dict:
        """Получить все тексты бота."""
        try:
            all_texts = {}
            for text in cls.scan():
                all_texts[text.key] = text.text
            log_tg(f"{all_texts}")
            return all_texts
        except Exception as e:
            logger.error(f"Ошибка при получении всех текстов: {e}")
            return {}

    @classmethod
    def update_text(cls, key: str, new_text: str) -> bool:
        """Обновить текст бота."""
        try:
            text_obj = cls.get(key)
            text_obj.text = new_text
            text_obj.save()
            return True
        except cls.DoesNotExist:
            logger.warning(f"Текст с ключом '{key}' не найден при обновлении")
            return False
        except Exception as e:
            logger.error(f"Ошибка при обновлении текста '{key}': {e}")
            return False

    @classmethod
    def create_text(cls, key: str, text: str, description: str = None) -> 'BotTextModel':
        """Создать новый текст бота."""
        try:
            text_obj = cls(
                key=key,
                text=text,
                description=description
            )
            text_obj.save()
            return text_obj
        except Exception as e:
            logger.error(f"Ошибка при создании текста '{key}': {e}")
            return None
