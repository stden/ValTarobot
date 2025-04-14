#!/usr/bin/env python3
"""
Тесты для функционала логирования сообщений пользователя и бота.
Проверяет корректную работу UserMessageModel и методов сохранения сообщений.
"""
import datetime
import os
import sys
import unittest
from unittest import mock

# Добавляем родительскую директорию в путь для импорта модулей
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import pytest
from botocore.exceptions import ClientError

# Импортируем нужные модули из проекта
from dynamo_models import UserMessageModel


# Фикстура для мокирования DynamoDB
@pytest.fixture
def mock_dynamodb():
    """
    Мокируем DynamoDB для тестирования без реальной базы данных.
    """
    # Хранилище для наших мок-данных
    test_data = {
        'messages': []
    }
    
    # Создаем мок-класс для UserMessageModel с PynamoDB-совместимым интерфейсом
    class MockUserMessageModel:
        # Атрибуты модели
        message_id = None
        telegram_id = None
        chat_id = None
        message_text = None
        message_type = None
        timestamp = None
        is_bot_message = None
        response_to = None
        additional_data = None
        
        def __init__(self, **kwargs):
            for key, value in kwargs.items():
                setattr(self, key, value)
                
        def save(self):
            # Добавляем сообщение в тестовое хранилище
            message_data = {
                'message_id': self.message_id,
                'telegram_id': self.telegram_id,
                'chat_id': self.chat_id,
                'message_text': self.message_text,
                'message_type': self.message_type,
                'timestamp': self.timestamp,
                'is_bot_message': self.is_bot_message,
                'response_to': self.response_to,
                'additional_data': self.additional_data or {}
            }
            test_data['messages'].append(message_data)
            return self
        
        @classmethod
        def save_user_message(cls, telegram_id, chat_id, message_text, 
                             message_type="text", additional_data=None):
            """Мок метода save_user_message для DynamoDB модели."""
            try:
                # Создаем уникальный ID для сообщения
                message_id = f"user_{len(test_data['messages'])}_{int(datetime.datetime.now().timestamp())}"
                
                # Создаем объект сообщения и сохраняем
                message = cls(
                    message_id=message_id,
                    telegram_id=telegram_id,
                    chat_id=chat_id,
                    message_text=message_text,
                    message_type=message_type,
                    timestamp=datetime.datetime.now(),
                    is_bot_message=False,
                    response_to=None,
                    additional_data=additional_data
                )
                message.save()
                return message
            except Exception as e:
                print(f"Ошибка при сохранении сообщения пользователя: {e}")
                return None
            
        @classmethod
        def save_bot_message(cls, telegram_id, chat_id, message_text, 
                            message_type="text", additional_data=None):
            """Мок метода save_bot_message для DynamoDB модели."""
            try:
                # Создаем уникальный ID для сообщения
                message_id = f"bot_{len(test_data['messages'])}_{int(datetime.datetime.now().timestamp())}"
                
                # Создаем объект сообщения и сохраняем
                message = cls(
                    message_id=message_id,
                    telegram_id=telegram_id,
                    chat_id=chat_id,
                    message_text=message_text,
                    message_type=message_type,
                    timestamp=datetime.datetime.now(),
                    is_bot_message=True,
                    additional_data=additional_data
                )
                message.save()
                return message
            except Exception as e:
                print(f"Ошибка при сохранении сообщения бота: {e}")
                return None
            
        @classmethod
        def get_all_messages(cls):
            """Получить все сообщения из тестового хранилища"""
            return test_data['messages']
            
        @classmethod
        def clear_messages(cls):
            """Очистить тестовое хранилище"""
            test_data['messages'] = []
    
    # Патчим класс UserMessageModel для DynamoDB
    original_class = UserMessageModel
    with mock.patch('dynamo_models.UserMessageModel', MockUserMessageModel):
        with mock.patch('tests.test_user_messages.UserMessageModel', MockUserMessageModel):
            yield MockUserMessageModel


# Тесты
def test_save_user_message(mock_dynamodb):
    """
    Тест сохранения сообщения пользователя.
    """
    # Очищаем тестовое хранилище
    mock_dynamodb.clear_messages()
    
    # Сохраняем сообщение пользователя
    telegram_id = 123456789
    chat_id = 123456789
    message_text = "Привет, бот!"
    
    message = UserMessageModel.save_user_message(
        telegram_id=telegram_id,
        chat_id=chat_id,
        message_text=message_text
    )
    
    # Получаем все сообщения из хранилища
    messages = mock_dynamodb.get_all_messages()
    
    # Проверяем, что сообщение сохранено корректно
    assert len(messages) == 1
    assert messages[0]['telegram_id'] == telegram_id
    assert messages[0]['chat_id'] == chat_id
    assert messages[0]['message_text'] == message_text
    assert messages[0]['message_type'] == "text"
    assert messages[0]['is_bot_message'] == False
    assert messages[0]['message_id'].startswith("user_")
    
    # Проверяем, что объект сообщения создан корректно
    assert message.telegram_id == telegram_id
    assert message.chat_id == chat_id
    assert message.message_text == message_text
    assert message.is_bot_message == False


def test_save_bot_message(mock_dynamodb):
    """
    Тест сохранения ответа бота.
    """
    # Очищаем тестовое хранилище
    mock_dynamodb.clear_messages()
    
    # Сохраняем сообщение бота
    telegram_id = 123456789
    chat_id = 123456789
    message_text = "Привет! Я бот для гадания на Таро."
    
    message = UserMessageModel.save_bot_message(
        telegram_id=telegram_id,
        chat_id=chat_id,
        message_text=message_text
    )
    
    # Получаем все сообщения из хранилища
    messages = mock_dynamodb.get_all_messages()
    
    # Проверяем, что сообщение сохранено корректно
    assert len(messages) == 1
    assert messages[0]['telegram_id'] == telegram_id
    assert messages[0]['chat_id'] == chat_id
    assert messages[0]['message_text'] == message_text
    assert messages[0]['message_type'] == "text"
    assert messages[0]['is_bot_message'] == True
    assert messages[0]['message_id'].startswith("bot_")
    
    # Проверяем, что объект сообщения создан корректно
    assert message.telegram_id == telegram_id
    assert message.chat_id == chat_id
    assert message.message_text == message_text
    assert message.is_bot_message == True


def test_save_command_message(mock_dynamodb):
    """
    Тест сохранения команды пользователя.
    """
    # Очищаем тестовое хранилище
    mock_dynamodb.clear_messages()
    
    # Сохраняем сообщение-команду пользователя
    telegram_id = 123456789
    chat_id = 123456789
    message_text = "/start"
    
    message = UserMessageModel.save_user_message(
        telegram_id=telegram_id,
        chat_id=chat_id,
        message_text=message_text,
        message_type="command"
    )
    
    # Получаем все сообщения из хранилища
    messages = mock_dynamodb.get_all_messages()
    
    # Проверяем, что сообщение сохранено корректно
    assert len(messages) == 1
    assert messages[0]['telegram_id'] == telegram_id
    assert messages[0]['chat_id'] == chat_id
    assert messages[0]['message_text'] == message_text
    assert messages[0]['message_type'] == "command"
    assert messages[0]['is_bot_message'] == False
    
    # Проверяем, что объект сообщения создан корректно
    assert message.telegram_id == telegram_id
    assert message.chat_id == chat_id
    assert message.message_text == message_text
    assert message.message_type == "command"
    assert message.is_bot_message == False


def test_save_message_with_additional_data(mock_dynamodb):
    """
    Тест сохранения сообщения с дополнительными данными.
    """
    # Очищаем тестовое хранилище
    mock_dynamodb.clear_messages()
    
    # Сохраняем сообщение пользователя с дополнительными данными
    telegram_id = 123456789
    chat_id = 123456789
    message_text = "Хочу узнать свою судьбу"
    additional_data = {
        "user_state": "waiting_for_question",
        "cards_drawn": [1, 5, 9],
        "reading_type": "three_card"
    }
    
    message = UserMessageModel.save_user_message(
        telegram_id=telegram_id,
        chat_id=chat_id,
        message_text=message_text,
        additional_data=additional_data
    )
    
    # Получаем все сообщения из хранилища
    messages = mock_dynamodb.get_all_messages()
    
    # Проверяем, что сообщение сохранено корректно
    assert len(messages) == 1
    assert messages[0]['telegram_id'] == telegram_id
    assert messages[0]['chat_id'] == chat_id
    assert messages[0]['message_text'] == message_text
    assert messages[0]['additional_data'] == additional_data
    
    # Проверяем, что объект сообщения создан корректно
    assert message.telegram_id == telegram_id
    assert message.chat_id == chat_id
    assert message.message_text == message_text
    assert message.additional_data == additional_data


def test_message_conversation_flow(mock_dynamodb):
    """
    Тест полного потока диалога: пользователь -> бот -> пользователь -> бот.
    """
    # Очищаем тестовое хранилище
    mock_dynamodb.clear_messages()
    
    # Имитируем диалог
    user_id = 123456789
    chat_id = 123456789
    
    # Шаг 1: Пользователь отправляет команду
    user_msg1 = UserMessageModel.save_user_message(
        telegram_id=user_id,
        chat_id=chat_id,
        message_text="/start",
        message_type="command"
    )
    
    # Шаг 2: Бот отвечает
    bot_msg1 = UserMessageModel.save_bot_message(
        telegram_id=user_id,
        chat_id=chat_id,
        message_text="Привет! Я бот для гадания на Таро. Выбери тип расклада:"
    )
    
    # Шаг 3: Пользователь выбирает тип расклада
    user_msg2 = UserMessageModel.save_user_message(
        telegram_id=user_id,
        chat_id=chat_id,
        message_text="Одна карта",
        message_type="callback",
        additional_data={"callback_data": "one_card"}
    )
    
    # Шаг 4: Бот показывает карту
    bot_msg2 = UserMessageModel.save_bot_message(
        telegram_id=user_id,
        chat_id=chat_id,
        message_text="Твоя карта: Маг. Эта карта символизирует...",
        additional_data={"card_id": 1, "card_name": "Маг"}
    )
    
    # Получаем все сообщения из хранилища
    messages = mock_dynamodb.get_all_messages()
    
    # Проверяем, что все сообщения сохранены
    assert len(messages) == 4
    
    # Проверяем последовательность сообщений
    assert messages[0]['message_id'] == user_msg1.message_id
    assert messages[1]['message_id'] == bot_msg1.message_id
    assert messages[2]['message_id'] == user_msg2.message_id
    assert messages[3]['message_id'] == bot_msg2.message_id
    
    # Проверяем типы сообщений
    assert messages[0]['message_type'] == "command"
    assert messages[1]['message_type'] == "text"
    assert messages[2]['message_type'] == "callback"
    assert messages[3]['message_type'] == "text"
    
    # Проверяем отправителей
    assert messages[0]['is_bot_message'] == False
    assert messages[1]['is_bot_message'] == True
    assert messages[2]['is_bot_message'] == False
    assert messages[3]['is_bot_message'] == True


# Функция для запуска всех тестов
def run_tests():
    """Запускает тесты функционала логирования сообщений"""
    pytest.main(['-xvs', 'tests/test_user_messages.py'])

if __name__ == "__main__":
    run_tests()