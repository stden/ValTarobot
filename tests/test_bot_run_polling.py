"""
Тесты для проверки функции run_polling в bot.py.
"""
import os
import sys
import unittest
import asyncio
from unittest.mock import patch

# Добавляем корневой каталог проекта в путь Python
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))


# Импортируем моки для boto3 и DynamoDB


class TestBotRunPolling(unittest.TestCase):
    """Тесты для проверки запуска бота в режиме polling."""

    @patch('bot.logger')
    def test_run_bot_no_token(self, mock_logger):
        """Тест запуска бота без токена."""
        from bot import run_bot

        # Сохраняем старый токен и устанавливаем пустой для теста
        import sys
        old_token = sys.modules['bot'].BOT_TOKEN
        sys.modules['bot'].BOT_TOKEN = ""

        # Вызов функции запуска бота (теперь async)
        asyncio.run(run_bot())

        # Проверка логирования ошибки
        mock_logger.error.assert_called_with(
            "No bot token provided. Set the TELEGRAM_TOKEN environment variable."
        )

        # Возвращаем оригинальное значение токена
        sys.modules['bot'].BOT_TOKEN = old_token


if __name__ == '__main__':
    unittest.main()
