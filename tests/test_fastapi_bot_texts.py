"""
Тесты для FastAPI интерфейса управления текстами бота.
"""
import json
import pytest
from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from main_web import app
from models import BotText
from db import get_db_session


client = TestClient(app)


@pytest.fixture
def mock_db_session():
    """Мок-объект сессии базы данных."""
    session_mock = MagicMock(spec=Session)
    
    with patch('main_web.get_db_session') as get_db_session_mock:
        get_db_session_mock.return_value.__enter__.return_value = session_mock
        yield session_mock


def test_get_bot_texts(mock_db_session):
    """Тест получения всех текстов бота."""
    # Настройка мока
    mock_db_session.query.return_value.all.return_value = [
        MagicMock(id=1, key="test_key1", text="Тестовый текст 1 😎", description="Описание 1"),
        MagicMock(id=2, key="test_key2", text="Тестовый текст 2 🤣", description="Описание 2")
    ]
    
    response = client.get("/api/bot-texts")
    assert response.status_code == 200
    
    data = response.json()
    assert len(data) == 2
    assert data[0]["key"] == "test_key1"
    assert data[1]["key"] == "test_key2"


def test_get_bot_text_by_id(mock_db_session):
    """Тест получения текста бота по ID."""
    # Настройка мока
    mock_text = MagicMock(
        id=1, 
        key="test_key1", 
        text="Тестовый текст 1 😎",
        description="Описание теста"
    )
    mock_db_session.query.return_value.filter_by.return_value.first.return_value = mock_text
    
    response = client.get("/api/bot-text/1")
    assert response.status_code == 200
    
    data = response.json()
    assert data["id"] == 1
    assert data["key"] == "test_key1"
    assert data["text"] == "Тестовый текст 1 😎"
    assert data["description"] == "Описание теста"


def test_get_bot_text_by_id_not_found(mock_db_session):
    """Тест получения несуществующего текста бота по ID."""
    # Настройка мока
    mock_db_session.query.return_value.filter_by.return_value.first.return_value = None
    
    response = client.get("/api/bot-text/999")
    assert response.status_code == 404
    assert "detail" in response.json()


def test_get_bot_text_by_key(mock_db_session):
    """Тест получения текста бота по ключу."""
    # Настройка мока
    mock_text = MagicMock(
        id=1, 
        key="test_key1", 
        text="Тестовый текст 1 😎",
        description="Описание теста"
    )
    mock_db_session.query.return_value.filter_by.return_value.first.return_value = mock_text
    
    response = client.get("/api/bot-text/key/test_key1")
    assert response.status_code == 200
    
    data = response.json()
    assert data["id"] == 1
    assert data["key"] == "test_key1"
    assert data["text"] == "Тестовый текст 1 😎"
    assert data["description"] == "Описание теста"


def test_get_bot_text_by_key_not_found(mock_db_session):
    """Тест получения несуществующего текста бота по ключу."""
    # Настройка мока
    mock_db_session.query.return_value.filter_by.return_value.first.return_value = None
    
    response = client.get("/api/bot-text/key/nonexistent_key")
    assert response.status_code == 404
    assert "detail" in response.json()


def test_update_bot_text_by_id(mock_db_session):
    """Тест обновления текста бота по ID."""
    # Настройка мока
    mock_text = MagicMock(
        id=1, 
        key="test_key1", 
        text="Старый текст"
    )
    mock_db_session.query.return_value.filter_by.return_value.first.return_value = mock_text
    
    with patch('main_web.update_text', return_value=True):
        response = client.put(
            "/api/bot-text/1",
            json={"text": "Новый текст 🔥"}
        )
        assert response.status_code == 200
        
        data = response.json()
        assert data["success"] is True


def test_update_bot_text_by_id_not_found(mock_db_session):
    """Тест обновления несуществующего текста бота по ID."""
    # Настройка мока
    mock_db_session.query.return_value.filter_by.return_value.first.return_value = None
    
    response = client.put(
        "/api/bot-text/999",
        json={"text": "Новый текст"}
    )
    assert response.status_code == 404
    assert "detail" in response.json()


def test_update_bot_text_by_key(mock_db_session):
    """Тест обновления текста бота по ключу."""
    # Настройка мока
    mock_text = MagicMock(
        id=1, 
        key="test_key1", 
        text="Старый текст"
    )
    mock_db_session.query.return_value.filter_by.return_value.first.return_value = mock_text
    
    with patch('main_web.update_text', return_value=True):
        response = client.put(
            "/api/bot-text/key/test_key1",
            json={"text": "Новый текст 🚀"}
        )
        assert response.status_code == 200
        
        data = response.json()
        assert data["success"] is True


def test_update_bot_text_by_key_not_found(mock_db_session):
    """Тест обновления несуществующего текста бота по ключу."""
    # Настройка мока
    mock_db_session.query.return_value.filter_by.return_value.first.return_value = None
    
    response = client.put(
        "/api/bot-text/key/nonexistent_key",
        json={"text": "Новый текст"}
    )
    assert response.status_code == 404
    assert "detail" in response.json()