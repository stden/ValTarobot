"""
Base module for DynamoDB models.

This module contains common imports and configurations used by all model files.
"""
import logging
import uuid
from datetime import datetime, timedelta, timezone
from typing import Dict, List, Any, Optional

from pynamodb.attributes import (
    UnicodeAttribute, NumberAttribute, UTCDateTimeAttribute,
    BooleanAttribute, ListAttribute, MapAttribute
)
from pynamodb.models import Model

from logging_utils import log_tg

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Импортируем настройки из конфигурационного файла
from config import REGION, TABLE_PREFIX

# DynamoDB host configuration
DYNAMODB_HOST = None
