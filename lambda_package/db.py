from contextlib import contextmanager
import logging
import os

logger = logging.getLogger(__name__)

# Используем SQLAlchemy только если есть переменная DATABASE_URL
DATABASE_URL = os.environ.get('DATABASE_URL')

if DATABASE_URL:
    from sqlalchemy import create_engine
    from sqlalchemy.ext.declarative import declarative_base
    from sqlalchemy.orm import sessionmaker, scoped_session
    
    # Create SQLAlchemy engine
    engine = create_engine(DATABASE_URL, pool_pre_ping=True)
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base = declarative_base()
    
    # Create a thread-safe session factory
    db_session = scoped_session(SessionLocal)
else:
    # Заглушки для совместимости с DynamoDB
    engine = None
    Base = None
    db_session = None


def init_db():
    """Initialize the database."""
    if not DATABASE_URL:
        logger.info("Используется DynamoDB, инициализация SQLAlchemy не требуется")
        return
        
    try:
        from sqlalchemy.engine.reflection import Inspector
        
        # Получаем инспектор для проверки структуры базы данных
        inspector = Inspector.from_engine(engine)
        
        # Получаем существующие таблицы
        existing_tables = inspector.get_table_names()
        
        # Получаем таблицы, которые должны быть созданы
        tables_to_create = []
        for table in Base.metadata.sorted_tables:
            if table.name not in existing_tables:
                tables_to_create.append(table)
        
        if tables_to_create:
            # Создаем только несуществующие таблицы
            for table in tables_to_create:
                table.create(bind=engine)
            logger.info(f"Created {len(tables_to_create)} new tables: {', '.join(t.name for t in tables_to_create)}")
        else:
            logger.info("All database tables already exist, skipping creation")
        
    except Exception as e:
        logger.error(f"Error initializing database: {e}")
        raise


@contextmanager
def get_db_session():
    """Context manager to handle the database session."""
    if not DATABASE_URL:
        # Создаем имитацию сессии для DynamoDB
        class DummySession:
            def commit(self):
                pass
            def rollback(self):
                pass
            def close(self):
                pass
        yield DummySession()
        return
        
    session = db_session()
    try:
        yield session
        session.commit()
    except Exception as e:
        session.rollback()
        logger.error(f"Database error: {e}")
        raise
    finally:
        session.close()
