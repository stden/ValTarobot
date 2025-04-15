#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Простой скрипт для добавления недостающих текстов в DynamoDB.
"""

import logging
import boto3
import os
from boto3.dynamodb.conditions import Key

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Параметры DynamoDB
TABLE_NAME = "TarotBot-BotTexts"
REGION = "eu-north-1"

# Тексты для добавления
MISSING_TEXTS = {
    # Тексты для выбора раскладов
    "choose_option": "📋 Выбери тип расклада или действие:",
    "btn_daily": "🌞 Карта дня",
    "btn_custom": "🔮 Индивидуальный расклад",
    
    # Тексты для типов раскладов
    "layout_single": "🃏 Расклад на одной карте\nЭтот простой расклад поможет получить быстрый ответ на ваш вопрос.",
    "layout_three": "🃏🃏🃏 Расклад на трёх картах\nЭтот расклад показывает ваше прошлое, настоящее и будущее.",
    "layout_celtic": "✝️ Кельтский крест\nКлассический расклад из 10 карт, который даёт глубокое понимание ситуации.",
    
    # Тексты для процесса гадания
    "preparing_reading": "🧿 Подготавливаю расклад... Тасую колоду и выбираю карты для вас.",
    
    # Тексты для позиций карт в кельтском кресте
    "celtic_position_1": "1. Текущая ситуация",
    "celtic_position_2": "2. Препятствие или влияние",
    "celtic_position_3": "3. Корень проблемы",
    "celtic_position_4": "4. Прошлое",
    "celtic_position_5": "5. Ваш потенциал",
    "celtic_position_6": "6. Будущее",
    "celtic_position_7": "7. Ваше отношение к ситуации",
    "celtic_position_8": "8. Внешние влияния",
    "celtic_position_9": "9. Надежды и опасения",
    "celtic_position_10": "10. Итог",
    
    # Дополнительные тексты для кельтского креста
    "celtic_cross_header": "✝️ Кельтский крест\nГлубокий расклад, раскрывающий разные аспекты вашей ситуации:",
    "celtic_cross_note": "Внимательно изучите значения карт в каждой позиции:",
    "celtic_cross_footer": "🔮 Этот расклад даёт полную картину вашей ситуации. Обратите внимание на взаимосвязи между картами.",
    
    # Тексты для комплексного расклада
    "complex_welcome": "🧠 Комплексный расклад с аналитическими вопросами\nОпишите вашу ситуацию как можно подробнее, и я сформулирую вопросы для глубокого анализа.",
    "complex_refining": "🔍 Вот вопросы, которые я подготовила для вашего расклада:\n\n{questions}\n\nВы можете подтвердить эти вопросы или уточнить их (до 5 раз).",
    "complex_drawing": "🃏 Теперь вытяните карты для каждого вопроса. Нажмите на кнопку ниже.",
    "complex_interpretation": "🔮 Ваш комплексный расклад готов!\n\n{interpretation}",
    "complex_cancel": "❌ Расклад отменён. Вы можете начать новый расклад в любое время."
}

def main():
    """Основная функция для добавления текстов."""
    # Создаем клиент DynamoDB
    dynamodb = boto3.resource('dynamodb', region_name=REGION)
    table = dynamodb.Table(TABLE_NAME)
    
    added = 0
    updated = 0
    errors = 0
    
    # Получаем существующие ключи
    try:
        response = table.scan(AttributesToGet=['text_key'])
        existing_keys = {item['text_key'] for item in response.get('Items', [])}
        logger.info(f"Найдено {len(existing_keys)} существующих текстов")
        
        # Проходимся по всем текстам для добавления
        for key, value in MISSING_TEXTS.items():
            try:
                if key in existing_keys:
                    # Обновляем существующий текст
                    response = table.update_item(
                        Key={'text_key': key},
                        UpdateExpression='SET text_value = :val',
                        ExpressionAttributeValues={':val': value}
                    )
                    updated += 1
                    logger.info(f"Обновлен текст: {key}")
                else:
                    # Добавляем новый текст
                    response = table.put_item(
                        Item={
                            'text_key': key,
                            'text_value': value,
                            'description': f'Добавлено автоматически ({key})'
                        }
                    )
                    added += 1
                    logger.info(f"Добавлен текст: {key}")
            except Exception as e:
                errors += 1
                logger.error(f"Ошибка при обработке ключа {key}: {e}")
                
        logger.info(f"Результаты: добавлено {added}, обновлено {updated}, ошибок {errors}")
        
    except Exception as e:
        logger.error(f"Общая ошибка: {e}")

if __name__ == "__main__":
    main()