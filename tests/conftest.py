import pytest
import os
import unittest.mock as mock

# Импортируем фикстуры для мока моделей
from tests.conftest_mocks import patch_imports

@pytest.fixture(scope="session")
def aws_credentials():
    """Настройка тестовых учетных данных AWS."""
    os.environ['AWS_ACCESS_KEY_ID'] = 'testing'
    os.environ['AWS_SECRET_ACCESS_KEY'] = 'testing'
    os.environ['AWS_DEFAULT_REGION'] = 'us-east-1'
    
@pytest.fixture(scope="function")
def dynamodb(aws_credentials):
    """Создание мок-клиента DynamoDB для тестов."""
    dynamodb_mock = mock.MagicMock()
    
    # Настройка необходимых методов мока
    table_mock = mock.MagicMock()
    dynamodb_mock.Table.return_value = table_mock
    
    yield dynamodb_mock

@pytest.fixture(scope="function")
def sql_engine():
    """
    Совместимость с тестами, которые все еще используют SQLAlchemy.
    Этот фикстур добавлен для поддержания обратной совместимости со старыми тестами.
    """
    try:
        from sqlalchemy import create_engine
        from db import Base
        
        db_url = "sqlite:///:memory:"
        engine = create_engine(db_url)
        
        # Проверяем, существует ли Base и metadata
        if Base is not None and hasattr(Base, 'metadata'):
            Base.metadata.create_all(engine)
        
        yield engine
        
        # Очистка после тестов, если Base существует
        if Base is not None and hasattr(Base, 'metadata'):
            Base.metadata.drop_all(engine)
    except (ImportError, AttributeError):
        # Если нет SQLAlchemy или Base, просто возвращаем None
        yield None

@pytest.fixture(scope="function")
def db_session(sql_engine):
    """
    Совместимость с тестами, которые все еще используют SQLAlchemy.
    Этот фикстур добавлен для поддержания обратной совместимости со старыми тестами.
    """
    if sql_engine is None:
        # Если нет двигателя SQLAlchemy, возвращаем объект заглушки
        class DummySession:
            def commit(self): pass
            def rollback(self): pass
            def close(self): pass
        yield DummySession()
    else:
        try:
            from sqlalchemy.orm import sessionmaker, scoped_session
            
            connection = sql_engine.connect()
            transaction = connection.begin()
            
            session_factory = sessionmaker(bind=connection)
            Session = scoped_session(session_factory)
            session = Session()
            
            yield session
            
            Session.remove()
            transaction.rollback()
            connection.close()
        except ImportError:
            # Если нет SQLAlchemy, возвращаем объект заглушки
            class DummySession:
                def commit(self): pass
                def rollback(self): pass
                def close(self): pass
            yield DummySession()