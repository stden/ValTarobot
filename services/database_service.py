"""
Service for database operations.
This service handles all operations related to database initialization and management, including:
- Initializing the database
- Creating tables
- Populating default data
"""
import logging
from typing import Tuple

from config import get_db_config

# Setup logging
logger = logging.getLogger(__name__)

def init_db() -> bool:
    """
    Initialize the database.

    Returns:
        bool: True if initialization was successful, False otherwise
    """
    try:
        db_config = get_db_config()

        if db_config['type'] == 'postgresql':
            from db_postgresql import db_manager
            db_manager.init_db()
            logger.info("PostgreSQL database initialized successfully")
        else:
            from db import DynamoDBManager
            DynamoDBManager.init_db()
            logger.info("DynamoDB database initialized successfully")

        return True
    except Exception as e:
        logger.error(f"Error initializing database: {e}")
        return False

def create_tables() -> int:
    """
    Create tables in the database if they don't exist.

    Returns:
        int: Number of tables created
    """
    try:
        db_config = get_db_config()

        if db_config['type'] == 'postgresql':
            from db_postgresql import db_manager
            db_manager.create_tables()
            logger.info("PostgreSQL tables created")
            return 1  # Return 1 to indicate tables were created/verified
        else:
            from db import DynamoDBManager
            tables_created = DynamoDBManager.create_tables()
            logger.info(f"Created {tables_created} DynamoDB tables")
            return tables_created
    except Exception as e:
        logger.error(f"Error creating tables: {e}")
        return 0

def populate_default_data() -> bool:
    """
    Populate the database with default data.

    Returns:
        bool: True if population was successful, False otherwise
    """
    try:
        db_config = get_db_config()

        if db_config['type'] == 'postgresql':
            # PostgreSQL data population handled by init_postgresql.py
            logger.info("PostgreSQL default data population skipped (use init_postgresql.py)")
            return True
        else:
            from db import DynamoDBManager
            DynamoDBManager.populate_default_data()
            logger.info("DynamoDB default data populated successfully")
            return True
    except Exception as e:
        logger.error(f"Error populating default data: {e}")
        return False

def initialize_database() -> Tuple[bool, int, bool]:
    """
    Initialize the database, create tables, and populate default data.

    Returns:
        Tuple[bool, int, bool]:
            - bool: True if database initialization was successful
            - int: Number of tables created
            - bool: True if default data population was successful
    """
    try:
        # Initialize the database
        db_init = init_db()

        # Create tables if they don't exist
        tables_created = create_tables()

        # Populate default data if tables were created
        data_populated = False
        if tables_created > 0:
            data_populated = populate_default_data()

        logger.info(f"Database initialization complete: init={db_init}, tables_created={tables_created}, data_populated={data_populated}")
        return db_init, tables_created, data_populated
    except Exception as e:
        logger.error(f"Error during database initialization: {e}")
        return False, 0, False
