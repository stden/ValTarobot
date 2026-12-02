"""
Модуль для инициализации и конфигурации базы данных (DEPRECATED).
Этот модуль больше не используется - проект мигрирован на PostgreSQL.
Оставлен для обратной совместимости.
"""

import logging
from typing import List, Type

from logging_utils import log_tg

# Настройка логирования
logger = logging.getLogger(__name__)


class DynamoDBManager:
    """Менеджер для работы с DynamoDB (DEPRECATED - используйте PostgreSQL)."""

    _initialized = False
    _models: List = []

    @classmethod
    def register_model(cls, model):
        """Регистрирует модель для инициализации (DEPRECATED)."""
        logger.warning("DynamoDBManager.register_model is deprecated. Use PostgreSQL models instead.")
        pass

    @classmethod
    def init_db(cls, force: bool = False):
        """
        Инициализирует подключение к базе данных (DEPRECATED).

        Args:
            force (bool): Игнорируется
        """
        if cls._initialized and not force:
            logger.info("Database stub initialized (PostgreSQL migration complete)")
            return

        log_tg(f"🔷 PostgreSQL migration complete - DynamoDB stub loaded")
        cls._initialized = True
        logger.info("Database stub успешно инициализирован")

    @classmethod
    def create_tables(cls):
        """Создаёт таблицы (DEPRECATED - используйте PostgreSQL миграции)."""
        logger.warning("DynamoDBManager.create_tables is deprecated. Use PostgreSQL migrations instead.")
        return 0

    @classmethod
    def populate_default_data(cls):
        """Заполняет базу данных начальными данными (DEPRECATED)."""
        logger.warning("DynamoDBManager.populate_default_data is deprecated. Use PostgreSQL migrations instead.")
        return False

    @classmethod
    def ensure_initialized(cls):
        """Проверяет, что база данных инициализирована."""
        if not cls._initialized:
            cls.init_db()
        return cls._initialized


# Экспортируем функции для совместимости с существующим кодом
def init_dynamodb():
    """Legacy функция инициализации для совместимости (DEPRECATED)."""
    logger.warning("init_dynamodb is deprecated. Use PostgreSQL instead.")
    DynamoDBManager.init_db()
    return 0


def get_db_manager():
    """Возвращает экземпляр менеджера базы данных (DEPRECATED)."""
    logger.warning("get_db_manager is deprecated. Use PostgreSQL session instead.")
    return DynamoDBManager
