"""
Модуль для работы с текстами бота, хранящимися в DynamoDB.
Все тексты бота хранятся в DynamoDB и могут быть изменены через 
административный интерфейс.
"""
import os
import json
import logging
from typing import Dict, Optional, Any

from dynamo_models import BotTextModel, init_dynamodb

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def load_default_texts():
    """
    Загружает тексты по умолчанию из JSON-файла.
    Создает файл, если он не существует.

    Returns:
        dict: Словарь с текстами по умолчанию
    """
    default_texts_path = "default_bot_texts.json"

    # Если файл не существует, создаем пустой файл с базовыми текстами
    if not os.path.exists(default_texts_path):
        default_texts = {
            "start_greeting": "Привет! Я бот для гадания на Таро. Нажми /help для получения справки.",
            "help_message": "Доступные команды:\n/start - Начать работу с ботом\n/help - Показать эту справку\n/daily - Получить ежедневное гадание\n/history - Просмотреть историю гаданий",
            "card_description": "Карта: {name}\n\n{description}",
            "card_upright": "Прямое положение: {meaning}",
            "card_reversed": "Перевернутое положение: {meaning}",
            "daily_intro": "Ваша карта дня:",
            "daily_already_done": "Вы уже получили карту дня. Пожалуйста, попробуйте завтра.",
            "daily_result": "Ваша карта дня: {card_name}\n\n{meaning}",
            "reading_history_intro": "Ваша история гаданий:",
            "reading_history_empty": "У вас пока нет истории гаданий.",
            "reading_history_item": "Дата: {date}\nТип: {layout_type}\nКарты: {cards}",
            "error_message": "Произошла ошибка: {error}"
        }
        with open(default_texts_path, "w", encoding="utf-8") as f:
            json.dump(default_texts, f, ensure_ascii=False, indent=4)
        logger.info(f"Создан файл с текстами по умолчанию: {default_texts_path}")

    # Загружаем тексты из файла
    try:
        with open(default_texts_path, "r", encoding="utf-8") as f:
            texts = json.load(f)
        logger.info(f"Загружены тексты по умолчанию из файла: {default_texts_path}")
        return texts
    except Exception as e:
        logger.error(f"Ошибка при загрузке текстов по умолчанию: {e}")
        return {}

def populate_bot_texts():
    """
    Заполняет DynamoDB текстами бота из файла по умолчанию.
    """
    # Проверяем, существует ли таблица, если нет - инициализируем DynamoDB
    if not BotTextModel.exists():
        init_dynamodb()

    # Получаем тексты по умолчанию из файла
    default_texts = load_default_texts()

    count = 0
    # Для каждого текста по умолчанию
    for key, value in default_texts.items():
        try:
            # Проверяем, существует ли текст в базе
            try:
                BotTextModel.get(key)
                # Если текст есть, ничего не делаем
            except BotTextModel.DoesNotExist:
                # Если текста нет, добавляем его
                if isinstance(value, dict):
                    BotTextModel(
                        key=key, 
                        text=value.get("text", ""),
                        description=value.get("description")
                    ).save()
                else:
                    BotTextModel(key=key, text=value).save()
                count += 1
        except Exception as e:
            logger.error(f"Ошибка при добавлении текста {key}: {e}")

    if count > 0:
        logger.info(f"Тексты бота успешно добавлены в базу данных: {count} новых текстов")
    return count > 0

def get_text(key: str, **kwargs) -> str:
    """
    Получает текст из DynamoDB по ключу и форматирует его при необходимости.

    Args:
        key: Ключ текста
        **kwargs: Аргументы для форматирования строки

    Returns:
        str: Отформатированный текст
    """
    try:
        # Проверяем, существует ли таблица
        if not BotTextModel.exists():
            populate_bot_texts()

        # Используем статический метод класса модели
        return BotTextModel.get_text(key, **kwargs)
    except Exception as e:
        logger.error(f"Ошибка при получении текста {key}: {e}")
        return f"Text error: {key}"

def get_all_texts() -> Dict[str, str]:
    """
    Получает все тексты из DynamoDB.

    Returns:
        dict: Словарь с ключами и текстами
    """
    try:
        # Проверяем, существует ли таблица
        if not BotTextModel.exists():
            populate_bot_texts()

        # Используем статический метод класса модели
        return BotTextModel.get_all_texts()
    except Exception as e:
        logger.error(f"Ошибка при получении всех текстов: {e}")
        return {}

def update_text(key: str, new_text: str) -> bool:
    """
    Обновляет текст в DynamoDB.

    Args:
        key: Ключ текста
        new_text: Новый текст

    Returns:
        bool: True, если обновление успешно, иначе False
    """
    try:
        # Проверяем, существует ли таблица
        if not BotTextModel.exists():
            populate_bot_texts()

        # Используем статический метод класса модели
        return BotTextModel.update_text(key, new_text)
    except Exception as e:
        logger.error(f"Ошибка при обновлении текста {key}: {e}")
        return False

def create_text(key: str, text: str, description: str = None) -> bool:
    """
    Создает новый текст в DynamoDB.

    Args:
        key: Ключ текста
        text: Текст
        description: Описание текста

    Returns:
        bool: True, если создание успешно, иначе False
    """
    try:
        # Проверяем, существует ли таблица
        if not BotTextModel.exists():
            populate_bot_texts()

        # Создаем новый текст
        result = BotTextModel.create_text(key, text, description)
        if result is None:
            logger.error(f"Не удалось создать текст {key}: результат None")
            return False
        return True
    except Exception as e:
        logger.error(f"Ошибка при создании текста {key}: {e}")
        return False
