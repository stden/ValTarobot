import pytest
from fastapi.testclient import TestClient
import os
import sys
from main import app
from models import BotText

@pytest.fixture
def client():
    """Создание тестового клиента для FastAPI."""
    return TestClient(app)

def test_index(client):
    """Тест главной страницы."""
    response = client.get("/")
    assert response.status_code == 200
    assert "Таро-бот" in response.text

def test_get_bot_texts(client, db_session):
    """Тест API получения всех текстов бота."""
    # Создаем тестовые тексты
    text1 = BotText(key="test1", text="Тестовый текст 1")
    text2 = BotText(key="test2", text="Тестовый текст 2")
    db_session.add_all([text1, text2])
    db_session.commit()
    
    # Делаем запрос
    response = client.get("/api/bot-texts")
    
    # Проверяем ответ
    assert response.status_code == 200
    data = response.json()
    assert len(data) >= 2
    
    # Проверяем, что наши тестовые тексты есть в ответе
    keys = [item["key"] for item in data]
    assert "test1" in keys
    assert "test2" in keys

def test_get_bot_text(client, db_session):
    """Тест API получения конкретного текста бота."""
    # Создаем тестовый текст
    text = BotText(key="test_get", text="Тестовый текст для получения")
    db_session.add(text)
    db_session.commit()
    
    # Делаем запрос
    response = client.get(f"/api/bot-text/{text.id}")
    
    # Проверяем ответ
    assert response.status_code == 200
    data = response.json()
    assert data["key"] == "test_get"
    assert data["text"] == "Тестовый текст для получения"
    
    # Проверяем несуществующий текст
    response = client.get("/api/bot-text/9999")
    assert response.status_code == 404

def test_update_bot_text(client, db_session):
    """Тест API обновления текста бота."""
    # Создаем тестовый текст
    text = BotText(key="test_update", text="Старый текст")
    db_session.add(text)
    db_session.commit()
    
    # Делаем запрос на обновление
    new_text = "Новый обновленный текст"
    response = client.put(
        f"/api/bot-text/{text.id}",
        json={"text": new_text}
    )
    
    # Проверяем ответ
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    
    # Проверяем, что текст действительно обновился в базе
    updated_text = db_session.query(BotText).get(text.id)
    assert updated_text.text == new_text
    
    # Проверяем обновление несуществующего текста
    response = client.put(
        "/api/bot-text/9999",
        json={"text": "Текст для несуществующей записи"}
    )
    assert response.status_code == 404
    
    # Проверяем запрос без текста
    response = client.put(
        f"/api/bot-text/{text.id}",
        json={}
    )
    assert response.status_code == 422  # Pydantic валидация не пропустит