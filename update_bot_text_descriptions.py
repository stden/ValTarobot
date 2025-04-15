#!/usr/bin/env python3
"""
Скрипт для обновления описаний текстов бота в таблице TarotBot-BotTexts.
Этот скрипт добавляет или обновляет поле 'description' для каждой записи.
"""
import os
import logging
import boto3
from botocore.exceptions import ClientError

# Настройка логирования
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Импорт конфигурации
from config import AWS_REGION, TABLE_PREFIX

# Настройки
REGION = AWS_REGION  # Северная Европа (Стокгольм)
BOT_TEXTS_TABLE = f"{TABLE_PREFIX}BotTexts"

def load_descriptions():
    """
    Загружает словарь с описаниями для ключей текстов.
    Этот словарь содержит подробные описания для каждого ключа.
    """
    descriptions = {
        # Базовые тексты
        "welcome": "Приветственное сообщение при команде /start",
        "help": "Справочное сообщение при команде /help",
        "daily_help": "Справочное сообщение о ежедневной карте",
        "daily_unavailable": "Сообщение о недоступности ежедневной карты",
        "daily_available_soon": "Сообщение о скором доступе ежедневной карты",
        "card_description": "Шаблон описания карты",
        "reversed": "Текст для обозначения перевернутого положения карты",
        "error": "Сообщение об ошибке",
        "db_unavailable": "Сообщение о недоступности базы данных",
        "history_empty": "Сообщение при пустой истории чтений",
        "history_header": "Заголовок списка истории чтений",
        "history_item": "Шаблон элемента истории",
        "reading_custom_intro": "Введение для индивидуального расклада",
        "reading_type_prompt": "Запрос типа расклада",
        "reading_question_prompt": "Запрос вопроса для расклада",
        "single_card_intro": "Введение для расклада одной карты",
        "three_card_intro": "Введение для расклада трех карт",
        "celtic_cross_intro": "Введение для кельтского креста",
        "daily_intro": "Введение для ежедневной карты",
        "select_card_prompt": "Приглашение выбрать карту",
        
        # Кнопки
        "btn_single_card": "Текст кнопки для расклада одной карты",
        "btn_three_cards": "Текст кнопки для расклада трех карт",
        "btn_celtic_cross": "Текст кнопки для кельтского креста",
        "btn_draw_cards": "Текст кнопки для выбора карт",
        "btn_accept_questions": "Текст кнопки для принятия вопросов",
        "btn_refine_questions": "Текст кнопки для уточнения вопросов",
        "btn_show_interpretation": "Текст кнопки для показа интерпретации",
        
        # Комплексный расклад
        "complex_welcome": "Приветственное сообщение для комплексного расклада",
        "complex_refining": "Сообщение для уточнения вопросов",
        "complex_drawing": "Сообщение о выборе карт",
        "complex_interpretation": "Шаблон интерпретации комплексного расклада",
        "complex_cancel": "Сообщение при отмене комплексного расклада",
        "complex_confirm_questions": "Сообщение для подтверждения вопросов",
        "complex_questions_generated": "Сообщение о сгенерированных вопросах",
        
        # Кельтский крест
        "celtic_cross_layout": "Описание расклада Кельтский Крест",
        "celtic_cross_pos_1": "Описание позиции 1 в Кельтском Кресте (Настоящее)",
        "celtic_cross_pos_2": "Описание позиции 2 в Кельтском Кресте (Вызов/Преграда)",
        "celtic_cross_pos_3": "Описание позиции 3 в Кельтском Кресте (Прошлое)",
        "celtic_cross_pos_4": "Описание позиции 4 в Кельтском Кресте (Будущее)",
        "celtic_cross_pos_5": "Описание позиции 5 в Кельтском Кресте (Сознательное)",
        "celtic_cross_pos_6": "Описание позиции 6 в Кельтском Кресте (Бессознательное)",
        "celtic_cross_pos_7": "Описание позиции 7 в Кельтском Кресте (Ваше влияние)",
        "celtic_cross_pos_8": "Описание позиции 8 в Кельтском Кресте (Внешнее влияние)",
        "celtic_cross_pos_9": "Описание позиции 9 в Кельтском Кресте (Надежды и страхи)",
        "celtic_cross_pos_10": "Описание позиции 10 в Кельтском Кресте (Итог)",
        "celtic_cross_interpretation": "Шаблон интерпретации Кельтского Креста",
        
        # Промпты для OpenAI
        "single_card_prompt": "Промпт для OpenAI для расклада одной карты",
        "three_card_prompt": "Промпт для OpenAI для расклада трех карт",
        "celtic_cross_prompt": "Промпт для OpenAI для Кельтского Креста",
        "daily_card_prompt": "Промпт для OpenAI для ежедневной карты",
        "questions_generation_prompt": "Промпт для OpenAI для генерации вопросов",
        "complex_reading_prompt": "Промпт для OpenAI для комплексного расклада",
        
        # Статусы и метаданные
        "maintenance_mode": "Сообщение о режиме обслуживания",
        "version": "Информация о версии бота",
        "admin_contact": "Контактная информация администратора",
        "privacy_policy": "Политика конфиденциальности",
        "terms_of_service": "Условия использования"
    }
    
    # Возвращаем словарь с описаниями
    return descriptions

def update_descriptions():
    """
    Обновляет описания для текстов бота в DynamoDB.
    """
    try:
        # Инициализируем клиент DynamoDB напрямую с явными параметрами
        dynamodb = boto3.resource('dynamodb', region_name=REGION)
        logger.info(f"Подключение к DynamoDB в регионе {REGION}")
        
        # Получаем таблицу
        table = dynamodb.Table(BOT_TEXTS_TABLE)
        logger.info(f"Использование таблицы {BOT_TEXTS_TABLE}")
        
        # Загружаем описания
        descriptions = load_descriptions()
        logger.info(f"Загружено {len(descriptions)} описаний")
        
        # Получаем все элементы из таблицы
        response = table.scan()
        items = response.get('Items', [])
        logger.info(f"Найдено {len(items)} текстовых записей в БД")
        
        # Счетчики для статистики
        updated = 0
        skipped = 0
        added = 0
        
        # Обновляем описания для существующих элементов
        for item in items:
            key = item.get('key')
            
            if not key:
                logger.warning(f"Элемент без ключа: {item}")
                continue
                
            # Если ключ есть в словаре описаний
            if key in descriptions:
                # Получаем описание из нашего словаря
                new_description = descriptions[key]
                
                # Получаем текущее описание из элемента (если есть)
                current_description = item.get('description', '')
                
                # Проверяем, нужно ли обновлять описание
                if not current_description or current_description != new_description:
                    # Обновляем описание
                    try:
                        table.update_item(
                            Key={'key': key},
                            UpdateExpression='SET description = :desc',
                            ExpressionAttributeValues={':desc': new_description}
                        )
                        logger.info(f"Обновлено описание для ключа: {key}")
                        updated += 1
                    except ClientError as e:
                        logger.error(f"Ошибка при обновлении описания для ключа {key}: {str(e)}")
                else:
                    logger.info(f"Описание для ключа {key} уже актуально")
                    skipped += 1
            else:
                # Если ключа нет в словаре описаний, создаем стандартное описание
                generic_description = f"Текст бота с ключом '{key}'"
                
                try:
                    table.update_item(
                        Key={'key': key},
                        UpdateExpression='SET description = :desc',
                        ExpressionAttributeValues={':desc': generic_description}
                    )
                    logger.info(f"Добавлено стандартное описание для ключа: {key}")
                    added += 1
                except ClientError as e:
                    logger.error(f"Ошибка при добавлении описания для ключа {key}: {str(e)}")
        
        # Выводим итоговую статистику
        logger.info(f"Обновлено описаний: {updated}")
        logger.info(f"Пропущено (уже актуальны): {skipped}")
        logger.info(f"Добавлено стандартных описаний: {added}")
        logger.info(f"Всего обработано элементов: {updated + skipped + added}")
        
    except ClientError as e:
        logger.error(f"Ошибка при работе с DynamoDB: {str(e)}")
    except Exception as e:
        logger.error(f"Неожиданная ошибка: {str(e)}")

if __name__ == "__main__":
    update_descriptions()