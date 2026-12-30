"""
Base module for DynamoDB models.

This module contains common imports and configurations used by all model files.
"""
import logging

from pynamodb.attributes import (
    BooleanAttribute,
    ListAttribute,
    MapAttribute,
    NumberAttribute,
    UnicodeAttribute,
    UTCDateTimeAttribute,
)
from pynamodb.models import Model

from config import REGION, TABLE_PREFIX
from logging_utils import log_tg

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# DynamoDB host configuration
DYNAMODB_HOST = None

__all__ = [
    "BooleanAttribute",
    "DYNAMODB_HOST",
    "ListAttribute",
    "MapAttribute",
    "Model",
    "NumberAttribute",
    "REGION",
    "TABLE_PREFIX",
    "UTCDateTimeAttribute",
    "UnicodeAttribute",
    "log_tg",
    "logger",
]
