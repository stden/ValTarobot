#!/usr/bin/env python3
"""
Скрипт для тестирования подключения к DynamoDB и основных операций.
"""
import os
import sys
import boto3
from datetime import datetime
from botocore.exceptions import ClientError
from pynamodb.connection import Connection
import logging
import json
from pynamodb.exceptions import DoesNotExist

from dynamo_models import (
    CardModel, UserModel, ReadingModel, BotTextModel, 
    CardMap, init_dynamodb
)
import dynamo_bot_texts

# Настройка логирования
logging.basicConfig(level=logging.INFO, 
                    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def test_connection():
    """Тестирует подключение к DynamoDB."""
    try:
        # Инициализируем подключение
        connection = Connection()
        logger.info("Соединение с DynamoDB успешно установлено")
        return True
    except Exception as e:
        logger.error(f"Ошибка при подключении к DynamoDB: {e}")
        return False

def test_create_bot_text():
    """Тестирует создание текста бота в DynamoDB."""
    try:
        # Создаем тестовый текст
        test_key = "test_message"
        test_text = "Это тестовое сообщение, созданное для проверки DynamoDB"
        
        # Проверяем, существует ли текст
        try:
            existing_text = BotTextModel.get(test_key)
            logger.info(f"Текст с ключом {test_key} уже существует: {existing_text.text}")
            return True
        except DoesNotExist:
            # Создаем новый текст
            new_text = BotTextModel(
                key=test_key,
                text=test_text,
                description="Тестовое сообщение"
            )
            new_text.save()
            logger.info(f"Создан новый текст с ключом {test_key}")
            return True
    except Exception as e:
        logger.error(f"Ошибка при создании текста в DynamoDB: {e}")
        return False

def test_read_bot_texts():
    """Тестирует чтение текстов бота из DynamoDB."""
    try:
        # Получаем все тексты
        texts = dynamo_bot_texts.get_all_texts()
        logger.info(f"Получено текстов из DynamoDB: {len(texts)}")
        
        # Выводим несколько первых текстов
        count = 0
        for key, text in texts.items():
            if count < 3:  # Ограничиваем вывод тремя текстами для краткости
                logger.info(f"Ключ: {key}, Текст: {text[:50]}...")
            count += 1
        
        return True
    except Exception as e:
        logger.error(f"Ошибка при чтении текстов из DynamoDB: {e}")
        return False

def test_create_user():
    """Тестирует создание пользователя в DynamoDB."""
    try:
        # Создаем тестового пользователя
        test_user_id = 987654321
        
        # Получаем или создаем пользователя
        user = UserModel.get_or_create(
            telegram_id=test_user_id,
            username="test_user",
            first_name="Test",
            last_name="User"
        )
        
        logger.info(f"Пользователь с ID {test_user_id} успешно создан/получен")
        return True
    except Exception as e:
        logger.error(f"Ошибка при создании пользователя в DynamoDB: {e}")
        return False

def run_tests():
    """Запускает все тесты."""
    # Сначала проверяем соединение
    if not test_connection():
        logger.error("Тестирование прервано из-за ошибки соединения")
        return False
    
    # Проверяем, что необходимые таблицы созданы
    if init_dynamodb():
        logger.info("Таблицы DynamoDB успешно инициализированы")
    else:
        logger.error("Ошибка при инициализации таблиц DynamoDB")
        return False
    
    # Запускаем тесты
    tests = [
        ("Создание текста бота", test_create_bot_text),
        ("Чтение текстов бота", test_read_bot_texts),
        ("Создание пользователя", test_create_user)
    ]
    
    all_passed = True
    for name, test_func in tests:
        logger.info(f"Запуск теста: {name}")
        if test_func():
            logger.info(f"Тест '{name}' пройден успешно")
        else:
            logger.error(f"Тест '{name}' не пройден")
            all_passed = False
    
    return all_passed

if __name__ == "__main__":
    logger.info("Запуск тестов подключения к DynamoDB...")
    
    if run_tests():
        logger.info("Все тесты успешно пройдены!")
        sys.exit(0)
    else:
        logger.error("Некоторые тесты не пройдены")
        sys.exit(1)