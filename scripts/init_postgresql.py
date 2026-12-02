#!/usr/bin/env python3
"""
Initialize PostgreSQL database with tables and initial data.
"""

import logging
import sys

# Add parent directory to path
sys.path.append('..')

from config import get_db_config, DATABASE_URL, USE_POSTGRESQL
from db_postgresql import db_manager
from models.postgresql_models import Base

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def init_postgresql():
    """Initialize PostgreSQL database."""
    logger.info("Initializing PostgreSQL database...")
    
    # Check configuration
    db_config = get_db_config()
    
    if db_config['type'] != 'postgresql' or not USE_POSTGRESQL:
        logger.error("PostgreSQL is not enabled. Set USE_POSTGRESQL=True in environment")
        return False
    
    logger.info(f"Database URL: {DATABASE_URL.split('@')[1] if '@' in DATABASE_URL else 'configured'}")
    
    try:
        # Initialize database connection
        db_manager.init_db()
        
        # Create all tables
        logger.info("Creating database tables...")
        db_manager.create_tables()
        
        logger.info("PostgreSQL database initialized successfully!")
        
        # Test connection
        with db_manager.get_session() as session:
            # Get table names
            inspector = session.bind.inspect(session.bind)
            tables = inspector.get_table_names()
            
            logger.info(f"Created {len(tables)} tables:")
            for table in sorted(tables):
                logger.info(f"  - {table}")
        
        return True
        
    except Exception as e:
        logger.error(f"Error initializing PostgreSQL: {e}")
        return False
    finally:
        db_manager.close()


def drop_all_tables():
    """Drop all tables. Use with caution!"""
    logger.warning("Dropping all PostgreSQL tables...")
    
    try:
        db_manager.init_db()
        db_manager.drop_tables()
        logger.info("All tables dropped successfully")
        return True
    except Exception as e:
        logger.error(f"Error dropping tables: {e}")
        return False
    finally:
        db_manager.close()


def main():
    """Main function."""
    import argparse
    
    parser = argparse.ArgumentParser(description='Initialize PostgreSQL database')
    parser.add_argument('--drop', action='store_true', help='Drop all tables before creating')
    args = parser.parse_args()
    
    if args.drop:
        print("\nWARNING: This will DROP ALL TABLES in the database!")
        response = input("Are you sure you want to continue? (yes/no): ")
        if response.lower() != 'yes':
            print("Operation cancelled.")
            sys.exit(0)
        
        if not drop_all_tables():
            sys.exit(1)
    
    if init_postgresql():
        sys.exit(0)
    else:
        sys.exit(1)


if __name__ == "__main__":
    main()