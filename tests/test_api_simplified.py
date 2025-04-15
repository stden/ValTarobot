"""
Упрощенные интеграционные тесты для FastAPI API endpoints.
"""
import pytest
from fastapi.testclient import TestClient

from main_web import app

# Создаем тестовый клиент
@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


def test_get_bot_texts(client):
    """Тест API получения всех текстов бота."""
    response = client.get("/api/bot-texts")
    assert response.status_code == 200
    
    data = response.json()
    # Проверяем, что возвращается непустой список
    assert len(data) > 0
    # Проверяем, что каждый элемент имеет необходимые поля
    for item in data:
        assert "id" in item
        assert "key" in item
        assert "text" in item


def test_get_bot_text_by_id_not_found(client):
    """Тест API получения несуществующего текста бота по ID."""
    response = client.get("/api/bot-text/999999")
    assert response.status_code == 404


def test_get_bot_text_by_key_not_found(client):
    """Тест API получения несуществующего текста бота по ключу."""
    response = client.get("/api/bot-text/key/nonexistent_key")
    assert response.status_code == 404


def test_update_bot_text_by_key_not_found(client):
    """Тест API обновления несуществующего текста бота по ключу."""
    response = client.put(
        "/api/bot-text/key/nonexistent_key",
        json={"text": "Новый текст"}
    )
    assert response.status_code == 404