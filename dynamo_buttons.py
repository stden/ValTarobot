"""
Модуль для работы с кнопками Telegram бота, хранящимися в DynamoDB.
Все кнопки хранятся в DynamoDB и могут быть изменены через 
административный интерфейс.
"""
import os
import json
import logging
from typing import Dict, List, Optional, Any, Union

from dynamo_models import ButtonModel, init_dynamodb

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def load_default_buttons() -> Dict[str, Dict[str, Any]]:
    """
    Загружает кнопки по умолчанию из JSON-файла или из текстов бота.
    
    Returns:
        dict: Словарь с кнопками по умолчанию
    """
    from dynamo_bot_texts import get_all_texts
    
    # Получаем все тексты бота
    all_texts = get_all_texts()
    
    # Создаем словарь с кнопками из текстов
    default_buttons = {}
    
    # Маппинг ID кнопок на соответствующие ключи текстов
    button_text_map = {
        "daily_button": "btn_daily",
        "custom_button": "btn_custom",
        "one_card_button": "btn_one_card",
        "three_cards_button": "btn_three_cards",
        "celtic_cross_button": "btn_celtic_cross",
        "yes_button": "yes_button",
        "no_button": "no_button",
        "cancel_button": "cancel_button",
        "back_button": "back_button",
        "confirm_questions_button": "✅ Подтвердить вопросы",
        "refine_questions_button": "🔄 Уточнить вопросы"
    }
    
    # Соответствие callback_data для кнопок
    callback_data_map = {
        "daily_button": "daily",
        "custom_button": "custom",
        "one_card_button": "one_card",
        "three_cards_button": "three_cards",
        "celtic_cross_button": "celtic_cross",
        "yes_button": "yes",
        "no_button": "no",
        "cancel_button": "cancel",
        "back_button": "back",
        "confirm_questions_button": "confirm_questions",
        "refine_questions_button": "refine_questions"
    }
    
    # Категории для кнопок
    category_map = {
        "daily_button": "main_menu",
        "custom_button": "main_menu",
        "one_card_button": "reading_type",
        "three_cards_button": "reading_type",
        "celtic_cross_button": "reading_type",
        "yes_button": "confirmation",
        "no_button": "confirmation",
        "cancel_button": "navigation",
        "back_button": "navigation",
        "confirm_questions_button": "complex_reading",
        "refine_questions_button": "complex_reading"
    }
    
    # Описания для кнопок
    description_map = {
        "daily_button": "Кнопка для получения карты дня",
        "custom_button": "Кнопка для выбора индивидуального расклада",
        "one_card_button": "Кнопка для выбора расклада с одной картой",
        "three_cards_button": "Кнопка для выбора расклада с тремя картами",
        "celtic_cross_button": "Кнопка для выбора расклада Кельтский крест",
        "yes_button": "Кнопка подтверждения",
        "no_button": "Кнопка отказа",
        "cancel_button": "Кнопка отмены",
        "back_button": "Кнопка возврата",
        "confirm_questions_button": "Кнопка подтверждения вопросов в комплексном раскладе",
        "refine_questions_button": "Кнопка для уточнения вопросов в комплексном раскладе"
    }
    
    # Для каждой кнопки создаем запись
    for button_id, text_key in button_text_map.items():
        button_text = all_texts.get(text_key, f"Missing text: {text_key}")
        
        # Для специальных кнопок комплексного расклада используем прямой текст
        if button_id in ["confirm_questions_button", "refine_questions_button"]:
            button_text = text_key
        
        default_buttons[button_id] = {
            "text": button_text,
            "callback_data": callback_data_map.get(button_id),
            "category": category_map.get(button_id, "default"),
            "description": description_map.get(button_id),
            "is_visible": True  # По умолчанию все кнопки видимые
        }
    
    logger.info(f"Подготовлены данные для {len(default_buttons)} кнопок")
    return default_buttons

def populate_buttons() -> bool:
    """
    Заполняет DynamoDB кнопками из файла по умолчанию.
    
    Returns:
        bool: True если успешно, иначе False
    """
    # Проверяем, существует ли таблица, если нет - инициализируем DynamoDB
    if not ButtonModel.exists():
        init_dynamodb()
    
    # Получаем кнопки по умолчанию
    default_buttons = load_default_buttons()
    
    count = 0
    # Для каждой кнопки по умолчанию
    for button_id, button_data in default_buttons.items():
        try:
            # Проверяем, существует ли кнопка в базе
            try:
                ButtonModel.get(button_id)
                # Если кнопка есть, ничего не делаем
            except ButtonModel.DoesNotExist:
                # Если кнопки нет, добавляем её
                ButtonModel.create_button(
                    button_id=button_id,
                    text=button_data["text"],
                    callback_data=button_data.get("callback_data"),
                    url=button_data.get("url"),
                    category=button_data.get("category", "default"),
                    description=button_data.get("description"),
                    is_visible=True  # По умолчанию все кнопки видимые
                )
                count += 1
        except Exception as e:
            logger.error(f"Ошибка при добавлении кнопки {button_id}: {e}")
    
    if count > 0:
        logger.info(f"Кнопки успешно добавлены в базу данных: {count} новых кнопок")
    return count > 0

def get_button_text(button_id: str, check_visibility: bool = True) -> str:
    """
    Получает текст кнопки из DynamoDB по ID.
    
    Args:
        button_id: ID кнопки
        check_visibility: Если True, проверяет флаг видимости кнопки
        
    Returns:
        str: Текст кнопки или пустую строку, если кнопка не видна
    """
    try:
        # Проверяем, существует ли таблица
        if not ButtonModel.exists():
            populate_buttons()
        
        # Пытаемся получить кнопку
        try:
            button = ButtonModel.get(button_id)
            
            # Проверяем видимость, если необходимо
            if check_visibility and not button.is_visible:
                logger.info(f"Кнопка {button_id} не видима, возвращаем пустую строку")
                return ""
            
            return button.text
        except ButtonModel.DoesNotExist:
            logger.warning(f"Кнопка с ID '{button_id}' не найдена")
            return f"Button not found: {button_id}"
    except Exception as e:
        logger.error(f"Ошибка при получении текста кнопки {button_id}: {e}")
        return f"Button error: {button_id}"

def get_buttons_by_category(category: str, only_visible: bool = False) -> List[Dict[str, Any]]:
    """
    Получает все кнопки из указанной категории.
    
    Args:
        category: Категория кнопок
        only_visible: Если True, возвращает только видимые кнопки
        
    Returns:
        list: Список кнопок
    """
    try:
        # Проверяем, существует ли таблица
        if not ButtonModel.exists():
            populate_buttons()
        
        # Получаем кнопки
        buttons = ButtonModel.get_buttons_by_category(category, only_visible=only_visible)
        return [
            {
                "button_id": button.button_id,
                "text": button.text,
                "callback_data": button.callback_data,
                "url": button.url,
                "category": button.category,
                "is_visible": button.is_visible
            }
            for button in buttons
        ]
    except Exception as e:
        logger.error(f"Ошибка при получении кнопок категории {category}: {e}")
        return []

def get_all_buttons() -> List[Dict[str, Any]]:
    """
    Получает все кнопки из DynamoDB.
    
    Returns:
        list: Список кнопок
    """
    try:
        # Проверяем, существует ли таблица
        if not ButtonModel.exists():
            populate_buttons()
        
        # Получаем все кнопки
        return ButtonModel.get_all_buttons()
    except Exception as e:
        logger.error(f"Ошибка при получении всех кнопок: {e}")
        return []
        
def get_visible_buttons() -> List[Dict[str, Any]]:
    """
    Получает только видимые кнопки из DynamoDB.
    
    Returns:
        list: Список видимых кнопок
    """
    try:
        # Проверяем, существует ли таблица
        if not ButtonModel.exists():
            populate_buttons()
        
        # Получаем только видимые кнопки
        return ButtonModel.get_visible_buttons()
    except Exception as e:
        logger.error(f"Ошибка при получении видимых кнопок: {e}")
        return []

def update_button(button_id: str, **kwargs) -> bool:
    """
    Обновляет кнопку в DynamoDB.
    
    Args:
        button_id: ID кнопки
        **kwargs: Поля для обновления
        
    Returns:
        bool: True, если обновление успешно, иначе False
    """
    try:
        # Проверяем, существует ли таблица
        if not ButtonModel.exists():
            populate_buttons()
        
        # Обновляем кнопку
        return ButtonModel.update_button(button_id, **kwargs)
    except Exception as e:
        logger.error(f"Ошибка при обновлении кнопки {button_id}: {e}")
        return False

def create_button(button_id: str, text: str, callback_data: str = None, 
                 url: str = None, category: str = "default", 
                 description: str = None, is_visible: bool = True) -> bool:
    """
    Создает новую кнопку в DynamoDB.
    
    Args:
        button_id: ID кнопки
        text: Текст кнопки
        callback_data: Данные обратного вызова
        url: URL для кнопки
        category: Категория кнопки
        description: Описание кнопки
        is_visible: Флаг видимости кнопки, по умолчанию True
        
    Returns:
        bool: True, если создание успешно, иначе False
    """
    try:
        # Проверяем, существует ли таблица
        if not ButtonModel.exists():
            populate_buttons()
        
        # Создаем кнопку
        button = ButtonModel.create_button(
            button_id=button_id,
            text=text,
            callback_data=callback_data,
            url=url,
            category=category,
            description=description,
            is_visible=is_visible
        )
        return button is not None
    except Exception as e:
        logger.error(f"Ошибка при создании кнопки {button_id}: {e}")
        return False