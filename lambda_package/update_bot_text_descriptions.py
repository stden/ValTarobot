#!/usr/bin/env python3
"""
Скрипт для обновления поля description в таблице TarotBot-BotTexts.
Для каждого ключа в таблице добавляется подробное описание его назначения.
"""
import argparse
import logging
import os
import boto3
import json
from botocore.exceptions import ClientError
from dynamo_models import BotTextModel

# Настройка логирования
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Описания для каждого ключа в таблице BotTexts
BOT_TEXT_DESCRIPTIONS = {
    # Общие текстовые сообщения
    "welcome": "Приветственное сообщение, которое отправляется при первом взаимодействии с ботом или команде /start",
    "help": "Справочное сообщение, которое отправляется при использовании команды /help",
    "unknown_command": "Сообщение, отправляемое при получении неизвестной команды или текста",
    "service_unavailable": "Сообщение об ошибке, когда сервис временно недоступен",
    "error_message": "Общее сообщение об ошибке при непредвиденных ситуациях",
    "canceled": "Сообщение при отмене текущей операции",
    
    # Карта дня
    "daily_intro": "Вступительное сообщение для функции 'Карта дня'",
    "daily_success": "Сообщение при успешном получении карты дня",
    "daily_unavailable": "Сообщение, когда пользователь уже получил карту дня",
    "daily_unavailable_unknown": "Сообщение при ошибке с проверкой доступности карты дня",
    "getting_daily": "Сообщение в процессе получения карты дня",
    
    # Форматирование карт
    "card_header": "Заголовок для отображения информации о карте",
    "card_meaning_format": "Формат для отображения значения карты",
    "card_position_format": "Формат для отображения позиции карты в раскладе",
    "upright": "Текст для обозначения прямого положения карты",
    "reversed": "Текст для обозначения перевернутого положения карты",
    
    # Индивидуальный расклад
    "custom_welcome": "Приветственное сообщение для индивидуального расклада",
    "custom_question_prompt": "Запрос на ввод вопроса для индивидуального расклада",
    "custom_invalid_question": "Сообщение о некорректном вопросе для расклада",
    "custom_thinking": "Сообщение в процессе подготовки индивидуального расклада",
    "custom_select_layout": "Предложение выбрать тип расклада (одна карта, три карты, кельтский крест)",
    
    # Расклад одной карты
    "single_card_header": "Заголовок для расклада с одной картой",
    "single_card_drawing": "Сообщение в процессе выбора одной карты",
    "single_card_interpretation": "Описание интерпретации для расклада с одной картой",
    
    # Расклад трех карт
    "three_card_header": "Заголовок для расклада с тремя картами",
    "three_card_drawing": "Сообщение в процессе выбора трех карт",
    "three_card_interpretation": "Описание интерпретации для расклада с тремя картами",
    
    # Кельтский крест
    "celtic_cross_header": "Заголовок для расклада 'Кельтский крест'",
    "celtic_cross_drawing": "Сообщение в процессе выбора карт для расклада 'Кельтский крест'",
    "celtic_cross_interpretation": "Описание интерпретации для расклада 'Кельтский крест'",
    
    # История раскладов
    "history_empty": "Сообщение, когда история раскладов пуста",
    "history_intro": "Вступительное сообщение для отображения истории раскладов",
    "history_item_format": "Формат для отображения одного элемента истории",
    "history_error": "Сообщение об ошибке при получении истории раскладов",
    
    # Комплексный расклад
    "complex_welcome": "Приветственное сообщение для комплексного расклада",
    "complex_situation_prompt": "Запрос на описание ситуации для комплексного расклада",
    "complex_refining": "Сообщение о формировании вопросов для комплексного расклада",
    "complex_questions_preview": "Предварительный показ вопросов для комплексного расклада",
    "complex_drawing": "Сообщение в процессе выбора карт для комплексного расклада",
    "complex_interpretation": "Описание интерпретации для комплексного расклада",
    "complex_cancel": "Сообщение при отмене комплексного расклада",
    "complex_confirmation": "Запрос подтверждения перед началом комплексного расклада",
    
    # Кнопки и действия
    "button_yes": "Текст для кнопки согласия/подтверждения",
    "button_no": "Текст для кнопки отказа/отмены",
    "button_cancel": "Текст для кнопки отмены операции",
    "button_continue": "Текст для кнопки продолжения",
    "button_back": "Текст для кнопки возврата назад",
    "button_daily": "Текст для кнопки 'Карта дня'",
    "button_custom": "Текст для кнопки 'Индивидуальный расклад'",
    "button_history": "Текст для кнопки 'История раскладов'",
    "button_complex": "Текст для кнопки 'Комплексный расклад'",
    
    # Типы раскладов
    "layout_single": "Название расклада с одной картой",
    "layout_three": "Название расклада с тремя картами",
    "layout_celtic": "Название расклада 'Кельтский крест'",
    
    # Позиции в раскладах
    "position_past": "Название позиции 'Прошлое' в раскладе",
    "position_present": "Название позиции 'Настоящее' в раскладе",
    "position_future": "Название позиции 'Будущее' в раскладе",
    "position_situation": "Название позиции 'Ситуация' в раскладе",
    "position_obstacle": "Название позиции 'Препятствие' в раскладе",
    "position_advice": "Название позиции 'Совет' в раскладе",
    "position_external": "Название позиции 'Внешние влияния' в раскладе",
    "position_hopes": "Название позиции 'Надежды и страхи' в раскладе",
    "position_outcome": "Название позиции 'Исход' в раскладе",
}

def update_text_descriptions():
    """Обновляет описания для всех текстов бота в таблице."""
    logger.info("Начало обновления описаний текстов бота")
    
    # Получаем все существующие тексты
    try:
        all_texts = list(BotTextModel.scan())
        logger.info(f"Найдено {len(all_texts)} текстов в базе данных")
    except Exception as e:
        logger.error(f"Ошибка при получении текстов из базы данных: {e}")
        return False
    
    # Счетчики для статистики
    updated_count = 0
    skipped_count = 0
    error_count = 0
    no_description_count = 0
    
    # Обновляем описания
    for text in all_texts:
        key = text.key
        try:
            # Если ключ есть в словаре описаний
            if key in BOT_TEXT_DESCRIPTIONS:
                description = BOT_TEXT_DESCRIPTIONS[key]
                
                # Если описание уже установлено и совпадает, пропускаем
                if text.description == description:
                    logger.debug(f"Пропуск ключа '{key}': описание уже установлено")
                    skipped_count += 1
                    continue
                
                # Обновляем описание
                text.description = description
                text.save()
                logger.info(f"Обновлено описание для ключа '{key}'")
                updated_count += 1
            else:
                # Ключ не найден в словаре описаний
                logger.warning(f"Для ключа '{key}' нет описания в словаре")
                no_description_count += 1
        except Exception as e:
            logger.error(f"Ошибка при обновлении описания для ключа '{key}': {e}")
            error_count += 1
    
    # Выводим итоговую статистику
    logger.info(f"Обновление завершено. Результаты:")
    logger.info(f"  - Обновлено описаний: {updated_count}")
    logger.info(f"  - Пропущено (уже установлены): {skipped_count}")
    logger.info(f"  - Ключи без описаний: {no_description_count}")
    logger.info(f"  - Ошибки при обновлении: {error_count}")
    
    return True

def get_missing_descriptions():
    """Получает список ключей, для которых нет описаний в словаре."""
    try:
        all_texts = list(BotTextModel.scan())
        missing_keys = [text.key for text in all_texts if text.key not in BOT_TEXT_DESCRIPTIONS]
        
        if missing_keys:
            logger.info(f"Найдено {len(missing_keys)} ключей без описаний:")
            for key in missing_keys:
                logger.info(f"  - {key}")
                
        return missing_keys
    except Exception as e:
        logger.error(f"Ошибка при получении ключей без описаний: {e}")
        return []

def add_description_for_key(key, description):
    """Добавляет описание для конкретного ключа."""
    try:
        # Получаем текст по ключу
        try:
            text = BotTextModel.get(key)
        except BotTextModel.DoesNotExist:
            logger.error(f"Ключ '{key}' не найден в базе данных")
            return False
        
        # Обновляем описание
        text.description = description
        text.save()
        logger.info(f"Добавлено описание для ключа '{key}'")
        return True
    except Exception as e:
        logger.error(f"Ошибка при добавлении описания для ключа '{key}': {e}")
        return False

def main():
    """Основная функция скрипта."""
    parser = argparse.ArgumentParser(description='Обновление описаний текстов бота')
    parser.add_argument('--key', help='Обновить описание только для указанного ключа')
    parser.add_argument('--description', help='Описание для указанного ключа')
    parser.add_argument('--list-missing', action='store_true', help='Вывести список ключей без описаний')
    parser.add_argument('--all', action='store_true', help='Обновить все описания из словаря')
    
    args = parser.parse_args()
    
    if args.list_missing:
        get_missing_descriptions()
    elif args.key and args.description:
        add_description_for_key(args.key, args.description)
    elif args.all:
        update_text_descriptions()
    else:
        parser.print_help()

if __name__ == "__main__":
    main()