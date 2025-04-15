#!/usr/bin/env python
"""
Скрипт для добавления недостающих текстов кнопок и текстов бота в базу данных DynamoDB.
Исправляет ошибки "Button error" и "Missing text".
"""
import logging
import sys
import os
import datetime
import boto3
from boto3.session import Session
from botocore.exceptions import ClientError

from dynamo_models import BotTextModel, ButtonModel, init_dynamodb
from dynamo_buttons import create_button, update_button, get_button_text
from dynamo_bot_texts import get_text

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def get_dynamodb_config():
    """Получает конфигурацию для DynamoDB."""
    # Получаем настройки из переменных окружения
    return {
        'region_name': os.environ.get('AWS_REGION', 'us-east-1'),
        'aws_access_key_id': os.environ.get('AWS_ACCESS_KEY_ID'),
        'aws_secret_access_key': os.environ.get('AWS_SECRET_ACCESS_KEY'),
        'endpoint_url': os.environ.get('DYNAMODB_ENDPOINT_URL')
    }

def add_missing_buttons():
    """Добавляет или обновляет недостающие кнопки в таблицу Tarot-Buttons."""
    try:
        # Инициализируем счетчики
        buttons_updated = 0
        buttons_created = 0
        
        # Проверяем, существует ли таблица
        if not ButtonModel.exists():
            logger.info("Таблица кнопок не существует, инициализируем DynamoDB")
            init_dynamodb()
        
        # Используем прямой доступ к модели ButtonModel для обхода ошибок с датами
        # Добавляем кнопку для расклада "Три карты"
        try:
            # Проверяем, существует ли кнопка
            try:
                existing_button = ButtonModel.get('three_card_button')
                # Обновляем текст кнопки
                existing_button.text = '🔮 Расклад "Три карты"'
                existing_button.save()
                logger.info(f"Кнопка 'three_card_button' успешно обновлена")
                buttons_updated += 1
            except ButtonModel.DoesNotExist:
                # Создаем кнопку напрямую через модель
                button = ButtonModel(
                    button_id='three_card_button',
                    text='🔮 Расклад "Три карты"',
                    callback_data='three_card_layout',
                    category='advanced_layouts',
                    description='Кнопка для выбора расклада "Три карты"',
                    is_visible=True
                )
                button.save()
                logger.info(f"Кнопка 'three_card_button' успешно создана")
                buttons_created += 1
        except Exception as e:
            logger.error(f"Ошибка при работе с кнопкой 'three_card_button': {e}")
        
        # Добавляем кнопку для расклада "Кельтский крест"
        try:
            # Проверяем, существует ли кнопка
            try:
                existing_button = ButtonModel.get('celtic_cross_button')
                # Обновляем текст кнопки
                existing_button.text = '🔮 Расклад "Кельтский крест"'
                existing_button.save()
                logger.info(f"Кнопка 'celtic_cross_button' успешно обновлена")
                buttons_updated += 1
            except ButtonModel.DoesNotExist:
                # Создаем кнопку напрямую через модель
                button = ButtonModel(
                    button_id='celtic_cross_button',
                    text='🔮 Расклад "Кельтский крест"',
                    callback_data='celtic_cross_layout',
                    category='advanced_layouts',
                    description='Кнопка для выбора расклада "Кельтский крест"',
                    is_visible=True
                )
                button.save()
                logger.info(f"Кнопка 'celtic_cross_button' успешно создана")
                buttons_created += 1
        except Exception as e:
            logger.error(f"Ошибка при работе с кнопкой 'celtic_cross_button': {e}")
        
        logger.info(f"Обновлено кнопок: {buttons_updated}")
        logger.info(f"Создано кнопок: {buttons_created}")
        return buttons_updated + buttons_created
        
    except Exception as e:
        logger.error(f"Ошибка при добавлении кнопок: {e}")
        return 0

def add_missing_bot_texts():
    """Добавляет недостающие тексты бота в таблицу BotTexts."""
    try:
        # Тексты для добавления
        texts_to_add = {
            'openaidailyenhanced': {
                'text': 'Усовершенствованное ежедневное чтение с использованием OpenAI. Полное описание карты и её значения в контексте дня с учетом перевернутого положения и дополнительными советами. 🔮✨',
                'description': 'Описание усовершенствованного ежедневного чтения с OpenAI'
            },
            'btn_three_cards': {
                'text': '🔮 Расклад "Три карты"',
                'description': 'Текст кнопки для расклада "Три карты"'
            },
            'btn_celtic_cross': {
                'text': '🔮 Расклад "Кельтский крест"',
                'description': 'Текст кнопки для расклада "Кельтский крест"'
            }
        }
        
        texts_updated = 0
        texts_created = 0
        
        for key, text_data in texts_to_add.items():
            try:
                # Проверяем, существует ли текст
                existing_text = BotTextModel.get(key)
                
                # Если текст существует, обновляем его
                existing_text.text = text_data['text']
                if text_data.get('description'):
                    existing_text.description = text_data['description']
                existing_text.save()
                texts_updated += 1
                logger.info(f"Текст '{key}' успешно обновлен")
                
            except BotTextModel.DoesNotExist:
                # Если текста нет, создаем его
                text_obj = BotTextModel.create_text(
                    key=key,
                    text=text_data['text'],
                    description=text_data.get('description')
                )
                if text_obj:
                    texts_created += 1
                    logger.info(f"Текст '{key}' успешно создан")
                else:
                    logger.warning(f"Не удалось создать текст '{key}'")
        
        logger.info(f"Обновлено текстов: {texts_updated}")
        logger.info(f"Создано текстов: {texts_created}")
        return texts_updated + texts_created
        
    except Exception as e:
        logger.error(f"Ошибка при добавлении текстов: {e}")
        return 0

def main():
    """Основная функция скрипта."""
    logger.info("Начинаем добавление недостающих кнопок и текстов")
    
    # Добавляем кнопки
    buttons_count = add_missing_buttons()
    logger.info(f"Добавлено/обновлено кнопок: {buttons_count}")
    
    # Добавляем тексты
    texts_count = add_missing_bot_texts()
    logger.info(f"Добавлено/обновлено текстов: {texts_count}")
    
    logger.info("Завершено добавление недостающих элементов")
    return buttons_count + texts_count

if __name__ == "__main__":
    main()