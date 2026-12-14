"""
Database module with support for PostgreSQL and DynamoDB.
"""

import logging
from contextlib import contextmanager
from typing import Optional, Generator

from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import QueuePool

from config import get_db_config, DATABASE_URL, SQLALCHEMY_ENGINE_OPTIONS
from models.postgresql_models import Base

logger = logging.getLogger(__name__)


class DatabaseManager:
    """Manager for PostgreSQL database operations."""
    
    def __init__(self):
        self._engine = None
        self._session_factory = None
        self._initialized = False
    
    def init_db(self, database_url: Optional[str] = None):
        """
        Initialize PostgreSQL database connection.
        
        Args:
            database_url: Database URL (defaults to config DATABASE_URL)
        """
        if self._initialized:
            logger.info("Database already initialized")
            return
        
        db_config = get_db_config()
        
        if db_config['type'] != 'postgresql':
            logger.warning("PostgreSQL not enabled in configuration")
            return
        
        url = database_url or DATABASE_URL
        
        # Create engine with connection pooling
        self._engine = create_engine(
            url,
            poolclass=QueuePool,
            echo=db_config.get('echo', False),
            **SQLALCHEMY_ENGINE_OPTIONS
        )
        
        # Add connection event listeners for better error handling
        @event.listens_for(self._engine, "connect")
        def receive_connect(dbapi_connection, connection_record):
            logger.debug("Database connection established")
        
        @event.listens_for(self._engine, "checkout")
        def receive_checkout(dbapi_connection, connection_record, connection_proxy):
            logger.debug("Connection checked out from pool")
        
        # Create session factory
        self._session_factory = sessionmaker(
            bind=self._engine,
            expire_on_commit=False
        )
        
        self._initialized = True
        logger.info(f"PostgreSQL database initialized: {url.split('@')[1] if '@' in url else 'local'}")
    
    def create_tables(self):
        """Create all tables defined in models."""
        if not self._initialized:
            raise RuntimeError("Database not initialized. Call init_db() first.")
        
        try:
            Base.metadata.create_all(self._engine)
            logger.info("Database tables created successfully")
        except Exception as e:
            logger.error(f"Error creating tables: {e}")
            raise
    
    def drop_tables(self):
        """Drop all tables. Use with caution!"""
        if not self._initialized:
            raise RuntimeError("Database not initialized. Call init_db() first.")
        
        try:
            Base.metadata.drop_all(self._engine)
            logger.warning("All database tables dropped")
        except Exception as e:
            logger.error(f"Error dropping tables: {e}")
            raise
    
    @contextmanager
    def get_session(self) -> Generator[Session, None, None]:
        """
        Get a database session with automatic commit/rollback.
        
        Usage:
            with db_manager.get_session() as session:
                user = session.query(User).filter_by(telegram_id=123).first()
        """
        if not self._initialized:
            raise RuntimeError("Database not initialized. Call init_db() first.")
        
        session = self._session_factory()
        try:
            yield session
            session.commit()
        except Exception as e:
            session.rollback()
            logger.error(f"Database session error: {e}")
            raise
        finally:
            session.close()
    
    def get_new_session(self) -> Session:
        """
        Get a new database session without context manager.
        Remember to close the session when done!
        """
        if not self._initialized:
            raise RuntimeError("Database not initialized. Call init_db() first.")
        
        return self._session_factory()
    
    def close(self):
        """Close database connection and dispose of the engine."""
        if self._engine:
            self._engine.dispose()
            logger.info("Database connection closed")
        self._initialized = False
    
    @property
    def engine(self):
        """Get the SQLAlchemy engine."""
        return self._engine
    
    @property
    def is_initialized(self):
        """Check if database is initialized."""
        return self._initialized


# Global database manager instance
db_manager = DatabaseManager()


# Helper functions for backward compatibility
def init_database():
    """Initialize database (backward compatibility)."""
    db_config = get_db_config()
    
    if db_config['type'] == 'postgresql':
        db_manager.init_db()
        return True
    else:
        # Fall back to DynamoDB initialization
        from db import init_dynamodb
        return init_dynamodb()


def get_session() -> Session:
    """Get a new database session (backward compatibility)."""
    return db_manager.get_new_session()


@contextmanager
def session_scope() -> Generator[Session, None, None]:
    """Provide a transactional scope for database operations."""
    with db_manager.get_session() as session:
        yield session