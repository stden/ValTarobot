"""
Centralized configuration module for ValTarobot.

This module loads configuration from environment variables and provides
default values for development environments. All configuration values
should be accessed through this module.

Environment variables can be set in a .env file in the project root.
"""
import os
from typing import Dict, Any, List, Optional

import dotenv

# Load environment variables from .env file
dotenv.load_dotenv()

# Helper function to parse boolean environment variables
def parse_bool(value: str, default: bool = False) -> bool:
    """Parse a string value as a boolean."""
    if not value:
        return default
    return value.lower() in ('true', 't', '1', 'yes', 'y')

# ======================================================================
# General Settings
# ======================================================================
class GeneralConfig:
    """General application settings."""
    # Debug mode
    DEBUG = parse_bool(os.environ.get('DEBUG', 'False'))

    # Environment (development, staging, production)
    ENVIRONMENT = os.environ.get('ENVIRONMENT', 'prod')

    # File paths
    TAROT_CARDS_FILE = os.environ.get('TAROT_CARDS_FILE', 'tarot_cards.json')
    DEFAULT_BOT_TEXTS_FILE = os.environ.get('DEFAULT_BOT_TEXTS_FILE', 'default_bot_texts.json')

# ======================================================================
# Telegram Bot Settings
# ======================================================================
class TelegramConfig:
    """Telegram bot settings."""
    # Bot token (required for bot functionality)
    TOKEN = os.environ.get('TELEGRAM_TOKEN')

    # For backward compatibility
    BOT_TOKEN = TOKEN

    # Webhook settings
    WEBHOOK_URL = os.environ.get('BOT_WEBHOOK_URL')
    USE_WEBHOOK = parse_bool(os.environ.get('USE_WEBHOOK', 'False'))

# ======================================================================
# AWS Settings (DEPRECATED - keeping for backward compatibility)
# ======================================================================
class AWSConfig:
    """AWS service settings (DEPRECATED)."""
    # S3 settings (only used if explicitly enabled)
    S3_BUCKET_NAME = os.environ.get('S3_BUCKET_NAME', '')
    USE_S3_FOR_IMAGES = parse_bool(os.environ.get('USE_S3_FOR_IMAGES', 'False'))
    S3_IMAGES_PREFIX = os.environ.get('S3_IMAGES_PREFIX', 'images/')

    # Deprecated settings - kept for backward compatibility
    REGION = None
    AWS_REGION = None
    ACCESS_KEY_ID = None
    SECRET_ACCESS_KEY = None
    DYNAMODB_HOST = None
    TABLE_PREFIX = None

# ======================================================================
# OpenAI Settings
# ======================================================================
class OpenAIConfig:
    """OpenAI API settings."""
    API_KEY = os.environ.get('OPENAI_API_KEY')
    MODEL = os.environ.get('OPENAI_MODEL', 'gpt-4')
    MAX_TOKENS = int(os.environ.get('OPENAI_MAX_TOKENS', 500))
    TEMPERATURE = float(os.environ.get('OPENAI_TEMPERATURE', 0.7))

# ======================================================================
# Database Settings
# ======================================================================
class DatabaseConfig:
    """Database configuration settings."""
    # PostgreSQL settings
    DATABASE_URL = os.environ.get('DATABASE_URL', 'postgresql://tarobot:Xbmeq1ZW2OK5Nz9KckdFtAsWVgGy55cb@138.201.250.178:5432/tarobot')
    USE_POSTGRESQL = parse_bool(os.environ.get('USE_POSTGRESQL', 'True'))
    
    # SQLAlchemy settings
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ECHO = parse_bool(os.environ.get('SQLALCHEMY_ECHO', 'False'))
    
    # Connection pool settings
    SQLALCHEMY_ENGINE_OPTIONS = {
        'pool_size': int(os.environ.get('DB_POOL_SIZE', '10')),
        'max_overflow': int(os.environ.get('DB_MAX_OVERFLOW', '20')),
        'pool_timeout': int(os.environ.get('DB_POOL_TIMEOUT', '30')),
        'pool_recycle': int(os.environ.get('DB_POOL_RECYCLE', '1800')),
    }

# ======================================================================
# Web Interface Settings
# ======================================================================
class WebConfig:
    """Web interface settings."""
    HOST = os.environ.get('WEB_HOST', '0.0.0.0')
    PORT = int(os.environ.get('WEB_PORT', 5000))
    FASTAPI_PORT = int(os.environ.get('FASTAPI_PORT', 8000))

# ======================================================================
# Backward Compatibility
# ======================================================================
# These variables are maintained for backward compatibility
# with existing code. New code should use the class-based structure above.

# General settings
DEBUG = GeneralConfig.DEBUG
ENVIRONMENT = GeneralConfig.ENVIRONMENT
TAROT_CARDS_FILE = GeneralConfig.TAROT_CARDS_FILE
DEFAULT_BOT_TEXTS_FILE = GeneralConfig.DEFAULT_BOT_TEXTS_FILE

# Telegram settings
TELEGRAM_TOKEN = TelegramConfig.TOKEN
BOT_TOKEN = TelegramConfig.BOT_TOKEN
BOT_WEBHOOK_URL = TelegramConfig.WEBHOOK_URL
USE_WEBHOOK = TelegramConfig.USE_WEBHOOK

# AWS settings (DEPRECATED)
REGION = None
AWS_REGION = None
AWS_ACCESS_KEY_ID = None
AWS_SECRET_ACCESS_KEY = None
TABLE_PREFIX = None
DYNAMODB_HOST = None
S3_BUCKET_NAME = AWSConfig.S3_BUCKET_NAME
USE_S3_FOR_IMAGES = AWSConfig.USE_S3_FOR_IMAGES

# OpenAI settings
OPENAI_API_KEY = OpenAIConfig.API_KEY

# Web settings
WEB_HOST = WebConfig.HOST
WEB_PORT = WebConfig.PORT
FASTAPI_PORT = WebConfig.FASTAPI_PORT

# Database settings
DATABASE_URL = DatabaseConfig.DATABASE_URL
USE_POSTGRESQL = DatabaseConfig.USE_POSTGRESQL
SQLALCHEMY_TRACK_MODIFICATIONS = DatabaseConfig.SQLALCHEMY_TRACK_MODIFICATIONS
SQLALCHEMY_ECHO = DatabaseConfig.SQLALCHEMY_ECHO
SQLALCHEMY_ENGINE_OPTIONS = DatabaseConfig.SQLALCHEMY_ENGINE_OPTIONS

def get_db_config() -> Dict[str, Any]:
    """
    Returns the configuration for the database.

    Returns:
        dict: Dictionary with database settings
    """
    # Always use PostgreSQL (DynamoDB is deprecated)
    return {
        'type': 'postgresql',
        'url': DATABASE_URL,
        'echo': SQLALCHEMY_ECHO,
        'track_modifications': SQLALCHEMY_TRACK_MODIFICATIONS,
        'engine_options': SQLALCHEMY_ENGINE_OPTIONS,
        'environment': ENVIRONMENT
    }
