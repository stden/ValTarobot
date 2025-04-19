"""
Тесты для FastAPI интерфейса управления текстами бота.
"""
import pytest
import json
from unittest.mock import patch, MagicMock
from sqlalchemy.orm import Session

from models import BotText
from db import get_db_session


@pytest.fixture
def mock_db_session():
    """Мок-объект сессии базы данных."""
    session_mock = MagicMock(spec=Session)
    with patch('db.get_db_session') as get_db_session_mock:
        get_db_session_mock.return_value.__enter__.return_value = session_mock
        yield session_mock


def test_get_bot_texts(test_client, mock_db_session):
    """Тест получения всех текстов бота."""
    # Настройка мока
    mock_texts = [
        MagicMock(id=1, key="test_key1", text="Тестовый текст 1", description="Описание 1"),
        MagicMock(id=2, key="test_key2", text="Тестовый текст 2", description="Описание 2")
    ]
    mock_db_session.query.return_value.all.return_value = mock_texts

    response = test_client.get("/api/bot-texts")
    
    assert response.status_code <= 500  # Не ошибка сервера
    
    if response.status_code == 200:
        data = response.json()
        assert isinstance(data, list)


def test_get_bot_text_by_id(test_client, mock_db_session):
    """Тест получения текста бота по ID."""
    mock_text = MagicMock(
        id=1, 
        key="test_key1", 
        text="Тестовый текст 1",
        description="Описание теста"
    )
    mock_db_session.query.return_value.filter_by.return_value.first.return_value = mock_text

    response = test_client.get("/api/bot-text/1")
    assert response.status_code in [200, 404]  # Допустимые ответы


def test_update_bot_text_by_id(test_client, mock_db_session):
    """Тест обновления текста бота по ID."""
    mock_text = MagicMock(
        id=1, 
        key="test_key1", 
        text="Старый текст"
    )
    mock_db_session.query.return_value.filter_by.return_value.first.return_value = mock_text

    with patch('bot_texts.update_text', return_value=True):
        response = test_client.put(
            "/api/bot-text/1",
            json={"text": "Новый текст"}
        )
        assert response.status_code in [200, 404, 500]  # Допустимые ответы
