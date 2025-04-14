"""
Тесты для проверки функции run_polling в bot.py.
"""
import os
import unittest
from unittest.mock import patch, MagicMock, call
import sys

# Добавляем корневой каталог проекта в путь Python
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

# Импортируем моки для boto3 и DynamoDB
from tests.mock_boto3 import mock_boto3

import pytest


class TestBotRunPolling(unittest.TestCase):
    """Тесты для проверки запуска бота в режиме polling."""

    @patch('bot.logger')
    @patch('bot.create_bot_application')
    @patch('bot.set_bot_commands')
    @patch('bot.os.path.exists')
    @patch('bot.open')
    @patch('bot.time.time')
    def test_run_bot_success(self, mock_time, mock_open, mock_exists, 
                             mock_set_commands, mock_create_app, mock_logger):
        """Тест успешного запуска бота."""
        from bot import run_bot, BOT_TOKEN
        
        # Сохраняем старый токен и устанавливаем новый для теста
        old_token = BOT_TOKEN
        import sys
        sys.modules['bot'].BOT_TOKEN = "test_token"
        
        # Настройка моков
        mock_exists.return_value = False  # Лок-файл не существует
        mock_time.return_value = 12345.0
        mock_app = MagicMock()
        mock_create_app.return_value = mock_app
        
        # Вызов функции запуска бота
        run_bot()
        
        # Проверки
        mock_create_app.assert_called_once()
        mock_set_commands.assert_called_once_with(mock_app)
        mock_app.run_polling.assert_called_once_with(
            drop_pending_updates=True, 
            allowed_updates=["message", "callback_query", "inline_query"]
        )
        
        # Возвращаем оригинальное значение токена
        sys.modules['bot'].BOT_TOKEN = old_token

    @patch('bot.logger')
    def test_run_bot_no_token(self, mock_logger):
        """Тест запуска бота без токена."""
        from bot import run_bot
        
        # Сохраняем старый токен и устанавливаем пустой для теста
        import sys
        old_token = sys.modules['bot'].BOT_TOKEN
        sys.modules['bot'].BOT_TOKEN = ""
        
        # Вызов функции запуска бота
        run_bot()
        
        # Проверка логирования ошибки
        mock_logger.error.assert_called_with(
            "No bot token provided. Set the TELEGRAM_TOKEN environment variable."
        )
        
        # Возвращаем оригинальное значение токена
        sys.modules['bot'].BOT_TOKEN = old_token

    @patch('bot.logger')
    @patch('bot.asyncio')
    def test_run_bot_polling_with_event_loop(self, mock_asyncio, mock_logger):
        """Тест запуска бота с обработкой event loop."""
        from bot import run_bot
        
        # Сохраняем старый токен и устанавливаем тестовый для теста
        import sys
        old_token = sys.modules['bot'].BOT_TOKEN
        sys.modules['bot'].BOT_TOKEN = "test_token"
        
        # Настраиваем моки
        with patch('bot.create_bot_application') as mock_create_app:
            mock_app = MagicMock()
            mock_create_app.return_value = mock_app
            
            # Настройка мока для open() при создании лок-файла
            with patch('bot.open', unittest.mock.mock_open()) as mock_file:
                # Настройка мока для os.path.exists
                with patch('bot.os.path.exists', return_value=False):
                    # Настройка мока для time.time
                    with patch('bot.time.time', return_value=12345.0):
                        # Настройка мока для set_bot_commands
                        with patch('bot.set_bot_commands'):
                            # Имитируем ошибку event loop
                            mock_asyncio.get_event_loop.side_effect = RuntimeError("No event loop")
                            mock_loop = MagicMock()
                            mock_asyncio.new_event_loop.return_value = mock_loop
                            
                            # Вызов функции run_bot, но перехватываем вызов run_polling
                            with patch.object(mock_app, 'run_polling', side_effect=Exception("Test error")):
                                run_bot()
                                
                                # Проверки
                                mock_asyncio.new_event_loop.assert_called_once()
                                mock_asyncio.set_event_loop.assert_called_once_with(mock_loop)
                                mock_logger.error.assert_called_with(
                                    "Error during bot polling: Test error",
                                    exc_info=True
                                )
        
        # Возвращаем оригинальное значение токена
        sys.modules['bot'].BOT_TOKEN = old_token


if __name__ == '__main__':
    unittest.main()