"""
Legacy интерфейсы для обратной совместимости.
Этот модуль предоставляет интерфейсы для кода, который ожидает SQLAlchemy структуру,
но при этом использует DynamoDB под капотом.
"""

from contextlib import contextmanager
import logging

# Настройка логирования
logger = logging.getLogger(__name__)

# Имитация Base из SQLAlchemy для совместимости с тестами
class Base:
    """Заглушка SQLAlchemy Base для совместимости с тестами."""
    metadata = type('Metadata', (), {
        'sorted_tables': [],
        'create_all': lambda self, bind=None: None,
        'drop_all': lambda self, bind=None: None
    })()

# Имитация сессии SQLAlchemy
class DummySession:
    """Заглушка сессии для совместимости с тестами."""
    def add(self, obj):
        pass
    
    def delete(self, obj):
        pass
    
    def query(self, *args, **kwargs):
        return self
    
    def filter(self, *args, **kwargs):
        return self
    
    def filter_by(self, **kwargs):
        return self
    
    def first(self):
        return None
    
    def all(self):
        return []
    
    def commit(self):
        pass
    
    def rollback(self):
        pass
    
    def close(self):
        pass

@contextmanager
def get_db_session():
    """Контекстный менеджер для совместимости с тестами, ожидающими сессию SQLAlchemy."""
    yield DummySession()

def init_db():
    """Legacy функция инициализации для совместимости с тестами."""
    from db import DynamoDBManager
    DynamoDBManager.init_db()
    return True
