#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Скрипт для добавления недостающих текстов бота для демонстрации.
Добавляет тексты, которые отображаются как "Missing text:" в интерфейсе бота.
"""

import logging
import boto3
from botocore.exceptions import ClientError
import os
import json

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Получаем настройки для DynamoDB
def get_dynamodb_config():
    config = {
        'region_name': os.environ.get('APP_REGION') or os.environ.get('AWS_REGION') or 'eu-north-1'
    }
    
    # Добавляем учетные данные, если они есть
    if os.environ.get('AWS_ACCESS_KEY_ID'):
        config['aws_access_key_id'] = os.environ.get('AWS_ACCESS_KEY_ID')
    if os.environ.get('AWS_SECRET_ACCESS_KEY'):
        config['aws_secret_access_key'] = os.environ.get('AWS_SECRET_ACCESS_KEY')
    
    logger.info(f"DynamoDB config: {config}")
    return config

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
    """Добавляет недостающие тексты в таблицу BotTexts."""
    # Подключаемся к DynamoDB
    dynamodb = boto3.resource('dynamodb', **get_dynamodb_config())
    table = dynamodb.Table('TarotBot-BotTexts')
    
    added_count = 0
    updated_count = 0
    error_count = 0
    
    # Сначала получаем список существующих ключей
    existing_keys = set()
    try:
        response = table.scan(ProjectionExpression='text_key')
        for item in response.get('Items', []):
            existing_keys.add(item['text_key'])
        
        # Обрабатываем постраничный результат, если есть
        while 'LastEvaluatedKey' in response:
            response = table.scan(
                ProjectionExpression='text_key',
                ExclusiveStartKey=response['LastEvaluatedKey']
            )
            for item in response.get('Items', []):
                existing_keys.add(item['text_key'])
    except Exception as e:
        logger.error(f"Ошибка при получении списка существующих ключей: {e}")
        return
    
    logger.info(f"Найдено {len(existing_keys)} существующих текстов.")
    
    # Добавляем недостающие тексты
    for key, text in MISSING_TEXTS.items():
        try:
            if key in existing_keys:
                # Обновляем существующий текст
                response = table.update_item(
                    Key={'text_key': key},
                    UpdateExpression='SET text_value = :val, description = :desc',
                    ExpressionAttributeValues={
                        ':val': text,
                        ':desc': f'Автоматически добавленный текст для демонстрации ({key})'
                    },
                    ReturnValues='UPDATED_NEW'
                )
                updated_count += 1
                logger.info(f"Обновлен текст: {key}")
            else:
                # Добавляем новый текст
                table.put_item(
                    Item={
                        'text_key': key,
                        'text_value': text,
                        'description': f'Автоматически добавленный текст для демонстрации ({key})'
                    }
                )
                added_count += 1
                logger.info(f"Добавлен текст: {key}")
        except Exception as e:
            logger.error(f"Ошибка при добавлении/обновлении текста {key}: {e}")
            error_count += 1
    
    logger.info(f"Итоги: добавлено {added_count}, обновлено {updated_count}, ошибок {error_count}")

def main():
    """Основная функция скрипта."""
    logger.info("Запуск скрипта для добавления недостающих текстов бота...")
    add_missing_texts()
    logger.info("Завершение работы скрипта.")

if __name__ == "__main__":
    main()