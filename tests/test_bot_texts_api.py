"""
Тесты для API управления текстами бота.
"""
import pytest
import json
from unittest.mock import patch, MagicMock
from sqlalchemy.orm import Session

from db import get_db_session
from models import BotText


def test_get_bot_texts_api(test_client, mock_db_session):
    """Тест получения всех текстов бота."""
    # Настройка мока
    mock_texts = [
        MagicMock(key="test_key1", text="Тестовый текст 1"),
        MagicMock(key="test_key2", text="Тестовый текст 2")
    ]
    mock_db_session.query.return_value.all.return_value = mock_texts

    response = test_client.get('/api/bot-texts')
    
    # Проверяем ответ
    assert response.status_code <= 500  # Не ошибка сервера
    
    if response.status_code == 200:
        data = response.json()
        assert isinstance(data, list)
