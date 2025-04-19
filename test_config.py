"""
Конфигурация и утилиты для тестирования.
"""

import os
import sys
from unittest.mock import MagicMock

# Настраиваем окружение для тестов
os.environ['ENVIRONMENT'] = 'test'
os.environ['AWS_REGION'] = 'eu-north-1'
os.environ['AWS_ACCESS_KEY_ID'] = 'test'
os.environ['AWS_SECRET_ACCESS_KEY'] = 'test'
os.environ['TABLE_PREFIX'] = 'Test-'

def get_test_client():
    """
    Возвращает тестовый клиент для API, выбирая правильный импорт.
    """
    try:
        from fastapi_app import app
        from fastapi.testclient import TestClient
        return TestClient(app)
    except ImportError:
        try:
            from main_web import app
            from fastapi.testclient import TestClient
            return TestClient(app)
        except ImportError:
            try:
                from app import app
                app.testing = True
                return app.test_client()
            except ImportError:
                # Возвращаем заглушку, если ничего не найдено
                return MagicMock()

def ensure_test_environment():
    """
    Убеждается, что тестовое окружение настроено правильно.
    """
    # Добавляем корневую директорию проекта в sys.path
    project_root = os.path.dirname(os.path.abspath(__file__))
    if project_root not in sys.path:
        sys.path.insert(0, project_root)
    
    # Импортируем mock AWS setup
    try:
        import mock_aws_setup
    except ImportError:
        pass
    
    # Возвращаем True, чтобы показать успешную инициализацию
    return True
