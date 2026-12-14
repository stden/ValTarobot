"""
Тесты для проверки правильной работы event loop в bot.py.
"""
import os
import unittest
from unittest.mock import patch, MagicMock, call
import sys

# Добавляем корневой каталог проекта в путь Python
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

# Импортируем моки для boto3 и DynamoDB
from tests.mock_boto3 import mock_boto3

import asyncio
import pytest


class TestBotEventLoop(unittest.TestCase):
    """Тесты для проверки правильной работы event loop в bot.py."""

    @patch('bot.logger')
    @patch('bot.ApplicationBuilder')
    @patch('asyncio.new_event_loop')
    @patch('asyncio.set_event_loop')
    def test_create_bot_application_with_event_loop(self, mock_set_event_loop, mock_new_event_loop, 
                                             mock_app_builder, mock_logger):
        """Тест создания приложения бота с настройкой event loop."""
        from bot import create_bot_application
        
        # Настройка мока для ApplicationBuilder
        mock_builder = MagicMock()
        mock_app_builder.return_value = mock_builder
        mock_builder.token.return_value = mock_builder
        mock_builder.build.return_value = MagicMock()
        
        # Настройка мока для asyncio
        mock_loop = MagicMock()
        mock_new_event_loop.return_value = mock_loop
        
        # Подготовка мока для get_me
        mock_application = mock_builder.build.return_value
        mock_application.bot.get_me.return_value = MagicMock(
            first_name="Test Bot",
            username="test_bot",
            id=123456789
        )
        
        # Вызов функции создания приложения бота
        application = create_bot_application()
        
        # Проверки вызовов
        mock_app_builder.assert_called_once()
        mock_builder.token.assert_called_once()
        mock_builder.build.assert_called_once()
        
        # Проверка логов
        mock_logger.info.assert_called()
        
        # Проверяем, что функция вернула приложение
        self.assertEqual(application, mock_application)

    @patch('bot.logger')
    def test_get_me_error_handling(self, mock_logger):
        """Тест обработки ошибок при получении информации о боте."""
        # Перехватываем только блок try-except внутри функции
        with patch('bot.ApplicationBuilder') as mock_app_builder:
            # Настройка мока для ApplicationBuilder
            mock_builder = MagicMock()
            mock_app_builder.return_value = mock_builder
            mock_builder.token.return_value = mock_builder
            mock_application = MagicMock()
            mock_builder.build.return_value = mock_application
            
            # Подготовка мока для get_me, который вызывает ошибку
            mock_application.bot.get_me.side_effect = Exception("Test error")
            
            # Вызов функции после патчей
            from bot import create_bot_application
            application = create_bot_application()
            
            # Проверка логирования ошибки
            mock_logger.error.assert_called_with(
                "Не удалось получить информацию о боте: Test error"
            )
            mock_logger.warning.assert_called()
            
            # Проверяем, что функция вернула приложение даже при ошибке
            self.assertEqual(application, mock_application)

    @patch('bot.logger')
    @patch('bot.ApplicationBuilder')
    @patch('asyncio.new_event_loop')
    @patch('asyncio.set_event_loop')
    @patch('asyncio.get_event_loop')
    def test_event_loop_creation(self, mock_get_event_loop, mock_set_event_loop, 
                             mock_new_event_loop, mock_app_builder, mock_logger):
        """Тест создания event loop в случае его отсутствия."""
        from bot import create_bot_application
        
        # Настройка мока для ApplicationBuilder
        mock_builder = MagicMock()
        mock_app_builder.return_value = mock_builder
        mock_builder.token.return_value = mock_builder
        mock_builder.build.return_value = MagicMock()
        
        # Настройка мока для asyncio
        mock_loop = MagicMock()
        mock_new_event_loop.return_value = mock_loop
        
        # Имитация RuntimeError при get_event_loop
        mock_get_event_loop.side_effect = RuntimeError("No event loop")
        
        # Вызов функции создания приложения бота
        application = create_bot_application()
        
        # Проверки
        mock_new_event_loop.assert_called()
        mock_set_event_loop.assert_called_with(mock_loop)


if __name__ == '__main__':
    unittest.main()