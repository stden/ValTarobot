#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Скрипт для прямого добавления недостающих текстов в DynamoDB с использованием SDK boto3.
Добавляет тексты, которые отображаются как "Missing text:" в интерфейсе бота.
"""

import logging
import boto3
from botocore.exceptions import ClientError
import os
import json
from config import AWS_REGION, AWS_ACCESS_KEY_ID, AWS_SECRET_ACCESS_KEY, TABLE_PREFIX

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Настройки для DynamoDB
TABLE_NAME = f"{TABLE_PREFIX}BotTexts"

# Тексты, которые нужно добавить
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

def add_missing_texts():
    """Добавляет недостающие тексты в таблицу DynamoDB."""
    try:
        # Подключаемся к DynamoDB
        dynamodb = boto3.resource(
            'dynamodb',
            region_name=AWS_REGION,
            aws_access_key_id=AWS_ACCESS_KEY_ID,
            aws_secret_access_key=AWS_SECRET_ACCESS_KEY
        )
        
        # Получаем таблицу
        table = dynamodb.Table(TABLE_NAME)
        
        # Счетчики для статистики
        added = 0
        updated = 0
        errors = 0
        
        # Получаем список существующих ключей
        existing_keys = set()
        try:
            response = table.scan(ProjectionExpression='text_key')
            for item in response.get('Items', []):
                if 'text_key' in item:
                    existing_keys.add(item['text_key'])
                    
            # Обрабатываем постраничный результат, если есть
            while 'LastEvaluatedKey' in response:
                response = table.scan(
                    ProjectionExpression='text_key',
                    ExclusiveStartKey=response['LastEvaluatedKey']
                )
                for item in response.get('Items', []):
                    if 'text_key' in item:
                        existing_keys.add(item['text_key'])
                        
            logger.info(f"Найдено {len(existing_keys)} существующих ключей")
            
        except Exception as e:
            logger.error(f"Ошибка при получении существующих ключей: {e}")
            return
        
        # Добавляем или обновляем тексты
        for key, text_value in MISSING_TEXTS.items():
            try:
                if key in existing_keys:
                    # Обновляем существующий текст
                    response = table.update_item(
                        Key={'text_key': key},
                        UpdateExpression='SET text_value = :val, description = :desc',
                        ExpressionAttributeValues={
                            ':val': text_value,
                            ':desc': f'Автоматически добавленный текст для демонстрации ({key})'
                        },
                        ReturnValues='UPDATED_NEW'
                    )
                    updated += 1
                    logger.info(f"Обновлен текст: {key}")
                else:
                    # Добавляем новый текст
                    table.put_item(
                        Item={
                            'text_key': key,
                            'text_value': text_value,
                            'description': f'Автоматически добавленный текст для демонстрации ({key})'
                        }
                    )
                    added += 1
                    logger.info(f"Добавлен текст: {key}")
                    
            except Exception as e:
                logger.error(f"Ошибка при добавлении/обновлении текста {key}: {e}")
                errors += 1
        
        logger.info(f"Итоги: добавлено {added}, обновлено {updated}, ошибок {errors}")
        
    except Exception as e:
        logger.error(f"Ошибка при работе с DynamoDB: {e}")

def main():
    """Основная функция скрипта."""
    logger.info("Запуск скрипта для добавления недостающих текстов бота...")
    add_missing_texts()
    logger.info("Завершение работы скрипта.")

if __name__ == "__main__":
    main()