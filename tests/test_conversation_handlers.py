"""
Тесты для проверки правильной настройки и работы ConversationHandler.
"""
import unittest
from unittest.mock import patch, MagicMock

import sys
import os
# Добавляем корневой каталог проекта в путь Python
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

# Импортируем моки для boto3 и DynamoDB
from tests.mock_boto3 import mock_boto3

import pytest


class TestConversationHandlers(unittest.TestCase):
    """Тесты для проверки ConversationHandler в различных модулях."""

    def test_dynamo_handlers_conversation_handler(self):
        """Тест настройки ConversationHandler в dynamo_handlers.py."""
        
        # Обход патчинга - импортируем модуль и проверяем параметр напрямую
        import dynamo_handlers
        import inspect
        
        # Проверяем исходный код функции на наличие 'per_chat=True'
        source_code = inspect.getsource(dynamo_handlers.get_handlers)
        
        # Проверка наличия параметра per_chat=True в исходном коде
        self.assertIn('per_chat=True', source_code)

    def test_complex_reading_handler_conversation_handler(self):
        """Тест настройки ConversationHandler в complex_reading_handler.py."""
        
        # Обход патчинга - импортируем модуль и проверяем параметр напрямую
        import complex_reading_handler
        
        # Проверяем, что ConversationHandler имеет параметр per_chat=True
        # Для этого получаем сам обработчик и проверяем его атрибуты
        handler = complex_reading_handler.complex_reading_handler
        
        # Проверка наличия атрибута per_chat с правильным значением
        self.assertTrue(hasattr(handler, 'per_chat'))
        self.assertTrue(handler.per_chat)

    def test_advanced_layouts_conversation_handler(self):
        """Тест настройки ConversationHandler в advanced_layouts.py."""
        
        # Обход патчинга - импортируем модуль и проверяем параметр напрямую
        import advanced_layouts
        
        # Проверяем, что ConversationHandler имеет параметр per_chat=True
        # Для этого получаем сам обработчик и проверяем его атрибуты
        handler = advanced_layouts.advanced_layout_handler
        
        # Проверка наличия атрибута per_chat с правильным значением
        self.assertTrue(hasattr(handler, 'per_chat'))
        self.assertTrue(handler.per_chat)


if __name__ == '__main__':
    unittest.main()