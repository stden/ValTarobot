import pytest
import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, scoped_session
from models import Base

@pytest.fixture(scope="session")
def engine():
    """Создание движка базы данных для тестов."""
    # Если доступна переменная окружения с адресом тестовой базы данных, используем её
    if "DATABASE_URL" in os.environ:
        db_url = os.environ["DATABASE_URL"]
    else:
        # В противном случае используем SQLite в памяти
        db_url = "sqlite:///:memory:"
    
    engine = create_engine(db_url)
    Base.metadata.create_all(engine)
    
    yield engine
    
    # Очистка после тестов
    Base.metadata.drop_all(engine)

@pytest.fixture(scope="function")
def db_session(engine):
    """Создание сессии базы данных для тестов."""
    connection = engine.connect()
    transaction = connection.begin()
    
    # Создаем сессию с транзакцией, которая откатывается после теста
    session_factory = sessionmaker(bind=connection)
    Session = scoped_session(session_factory)
    session = Session()
    
    yield session
    
    # Откатываем транзакцию после теста
    Session.remove()
    transaction.rollback()
    connection.close()