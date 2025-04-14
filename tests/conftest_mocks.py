"""
Mocks and fixtures для тестов, которые используют устаревшие модели SQLAlchemy.
"""
import pytest
import sys
from unittest.mock import MagicMock, patch

# Импортируем мок-модели, созданные специально для тестов
from tests.mock_models import Base, Card, User, Reading, ReadingCard, DailyReading, BotText


# Эта функция будет использоваться для патчинга импорта models
def mock_imports():
    """Создаем моки для импортов, чтобы тесты использовали наши мок-модели."""
    # Создаем мок-модуль models
    mock_module = MagicMock()
    
    # Устанавливаем атрибуты модуля
    mock_module.Base = Base
    mock_module.Card = Card
    mock_module.User = User
    mock_module.Reading = Reading
    mock_module.ReadingCard = ReadingCard
    mock_module.DailyReading = DailyReading
    mock_module.BotText = BotText
    
    # Добавляем мок-модуль в sys.modules
    sys.modules['models'] = mock_module
    
    # Добавляем уже сделанные патчи для moto
    mock_module_moto = MagicMock()
    
    # Создаем mock_dynamodb контекстный менеджер
    class MockDynamoDB:
        def __init__(self):
            pass
            
        def __enter__(self):
            return self
            
        def __exit__(self, exc_type, exc_val, exc_tb):
            pass
    
    mock_module_moto.dynamodb = MagicMock()
    mock_module_moto.dynamodb.mock_dynamodb = MockDynamoDB
    
    # Добавляем мок-модуль в sys.modules
    sys.modules['moto'] = mock_module_moto
    sys.modules['moto.dynamodb'] = mock_module_moto.dynamodb


@pytest.fixture(scope="session", autouse=True)
def patch_imports():
    """Автоматически вызываемый фикстур, который патчит импорты для всех тестов."""
    mock_imports()
    yield