"""
Интеграционные тесты для API endpoints.
"""
import time
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from main_web import app
from tests.test_models import TestBase, TestBotText
from tests.test_helpers import patch_bot_text_model
from db import get_db_session


# Создаем тестовую базу данных в памяти
@pytest.fixture
def db_engine():
    """Создает тестовую базу данных в памяти и возвращает движок."""
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestBase.metadata.create_all(engine)
    return engine


@pytest.fixture
def db_session(db_engine):
    """Создает сессию базы данных для тестов."""
    Session = sessionmaker(autocommit=False, autoflush=False, bind=db_engine)
    session = Session()

    # Добавляем тестовые данные с уникальными ключами для тестирования
    current_timestamp = int(time.time())
    test_texts = [
        TestBotText(key=f"test_key1_{current_timestamp}", text="Test text 1", description="Description 1"),
        TestBotText(key=f"test_key2_{current_timestamp}", text="Test text 2", description="Description 2"),
    ]
    session.add_all(test_texts)
    session.commit()

    yield session

    session.close()


@pytest.fixture
def client(db_session):
    """Создает тестовый клиент с переопределенной сессией базы данных."""
    # Переопределяем функцию get_db_session для тестов
    def _get_test_db():
        try:
            yield db_session
        finally:
            pass

    # Патчим зависимость
    app.dependency_overrides[get_db_session] = _get_test_db

    # Патчим модель BotText во всех необходимых местах
    with patch_bot_text_model():
        with TestClient(app) as test_client:
            yield test_client

    # Удаляем переопределение после тестов
    app.dependency_overrides = {}


def test_get_bot_texts(client, db_session):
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


def test_get_bot_text_by_id(client, db_session):
    """Тест API получения текста бота по ID."""
    # Получаем самый первый текст из базы данных
    text = db_session.query(TestBotText).first()

    response = client.get(f"/api/bot-text/{text.id}")
    assert response.status_code == 200

    data = response.json()
    # Проверяем наличие полей и соответствие ID
    assert "id" in data
    assert data["id"] == text.id
    assert "key" in data 
    assert data["key"] == text.key
    assert "text" in data


def test_get_bot_text_by_id_not_found(client):
    """Тест API получения несуществующего текста бота по ID."""
    response = client.get("/api/bot-text/999")
    assert response.status_code == 404


def test_get_bot_text_by_key(client, db_session):
    """Тест API получения текста бота по ключу."""
    # Получаем первый текст из базы данных для проверки
    text = db_session.query(TestBotText).first()

    response = client.get(f"/api/bot-text/key/{text.key}")
    assert response.status_code == 200

    data = response.json()
    assert "id" in data
    assert "key" in data
    assert data["key"] == text.key
    assert "text" in data
    assert data["text"] == text.text


def test_get_bot_text_by_key_not_found(client):
    """Тест API получения несуществующего текста бота по ключу."""
    response = client.get("/api/bot-text/key/nonexistent_key")
    assert response.status_code == 404


def test_update_bot_text(client, db_session):
    """Тест API обновления текста бота."""
    # Создаем тестовый текст
    text = TestBotText(key="test_update", text="Старый текст")
    db_session.add(text)
    db_session.commit()

    # Делаем запрос на обновление
    new_text = "Новый обновленный текст"
    response = client.put(
        f"/api/bot-text/{text.id}",
        json={"text": new_text}
    )
    assert response.status_code == 200

    # Проверяем, что текст обновился
    updated_text = db_session.query(TestBotText).filter_by(id=text.id).first()
    assert updated_text.text == new_text


def test_update_bot_text_by_key(client, db_session):
    """Тест API обновления текста бота по ключу."""
    # Находим существующий текст для обновления
    text = db_session.query(TestBotText).first()
    new_text = f"Новый текст по ключу {text.key} - {text.id}"

    response = client.put(
        f"/api/bot-text/key/{text.key}",
        json={"text": new_text}
    )
    assert response.status_code == 200

    # Проверяем, что текст обновился
    updated_text = db_session.query(TestBotText).filter_by(key=text.key).first()
    assert updated_text.text == new_text


def test_update_bot_text_by_key_not_found(client):
    """Тест API обновления несуществующего текста бота по ключу."""
    response = client.put(
        "/api/bot-text/key/nonexistent_key",
        json={"text": "Новый текст"}
    )
    assert response.status_code == 404
