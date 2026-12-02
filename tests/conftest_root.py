"""
Конфигурация pytest для тестирования бота.
Настраивает mock для AWS перед всеми тестами.
"""

import os
import sys
import pytest
from unittest.mock import MagicMock, AsyncMock

# Добавляем директорию проекта в sys.path
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

# Устанавливаем переменные окружения для тестов
os.environ['ENVIRONMENT'] = 'test'
os.environ['AWS_REGION'] = 'eu-north-1'
os.environ['AWS_ACCESS_KEY_ID'] = 'test'
os.environ['AWS_SECRET_ACCESS_KEY'] = 'test'
os.environ['TABLE_PREFIX'] = 'Test-'

# Применяем mock AWS перед импортом других модулей
import scripts.mock_aws_setup  # Импортируем напрямую - он автоматически применяет mock

# Импортируем legacy интерфейсы
from legacy_interfaces import Base, get_db_session, init_db

@pytest.fixture(scope="function")
def db_session():
    """Предоставляет сессию базы данных для тестов."""
    with get_db_session() as session:
        yield session

@pytest.fixture(scope="session", autouse=True)
def init_test_db():
    """Инициализирует тестовую базу данных."""
    # Инициализируем тестовую базу
    init_db()
    return True

@pytest.fixture
def mock_telegram_update(monkeypatch):
    """Mock для Telegram update объекта."""
    update = MagicMock()
    update.effective_user = MagicMock()
    update.effective_user.id = 12345
    update.effective_user.username = "test_user"
    update.effective_user.first_name = "Test"
    update.effective_user.last_name = "User"
    
    update.message = MagicMock()
    update.message.text = "/start"
    update.message.reply_text = AsyncMock()
    
    return update

@pytest.fixture
def mock_telegram_context(monkeypatch):
    """Mock для Telegram context объекта."""
    context = MagicMock()
    context.bot = MagicMock()
    context.bot.send_message = AsyncMock()
    
    return context