"""
Модуль для инициализации и конфигурации DynamoDB.
Единая точка входа для всех операций с базой данных.
"""

import logging
import os
from typing import Optional, List, Type

import boto3
from pynamodb.models import Model
from botocore.exceptions import ClientError

# Настройка логирования
logger = logging.getLogger(__name__)

# Импортируем настройки из конфигурационного файла
from config import AWS_REGION, ENVIRONMENT, DYNAMODB_HOST, TABLE_PREFIX, AWS_ACCESS_KEY_ID, AWS_SECRET_ACCESS_KEY


class DynamoDBManager:
    """Менеджер для работы с DynamoDB."""
    
    _initialized = False
    _models: List[Type[Model]] = []
    
    @classmethod
    def register_model(cls, model: Type[Model]):
        """Регистрирует модель для инициализации."""
        if model not in cls._models:
            cls._models.append(model)
            # Отключаем авто-создание таблиц при определении модели
            model.Meta.create_table = False
    
    @classmethod
    def init_db(cls, force: bool = False):
        """
        Инициализирует подключение к DynamoDB и настраивает все зарегистрированные модели.
        
        Args:
            force (bool): Если True, принудительно переинициализирует даже если уже инициализировано
        """
        if cls._initialized and not force:
            logger.info("DynamoDB уже инициализирована")
            return
        
        logger.info(f"Инициализация DynamoDB (регион: {AWS_REGION}, среда: {ENVIRONMENT})")
        
        # Настраиваем boto3 сессию с правильным регионом и учетными данными
        boto3_session = boto3.Session(
            aws_access_key_id=AWS_ACCESS_KEY_ID,
            aws_secret_access_key=AWS_SECRET_ACCESS_KEY,
            region_name=AWS_REGION
        )
        boto3.setup_default_session(
            aws_access_key_id=AWS_ACCESS_KEY_ID,
            aws_secret_access_key=AWS_SECRET_ACCESS_KEY,
            region_name=AWS_REGION
        )
        
        # Настраиваем host для локальной разработки
        if DYNAMODB_HOST:
            logger.info(f"Используется локальный DynamoDB по адресу: {DYNAMODB_HOST}")
        
        # Инициализируем все зарегистрированные модели
        for model in cls._models:
            try:
                # Устанавливаем host для каждой модели
                if DYNAMODB_HOST:
                    model.Meta.host = DYNAMODB_HOST
                
                logger.info(f"Инициализация модели {model.__name__}")
            except Exception as e:
                logger.error(f"Ошибка инициализации модели {model.__name__}: {e}")
        
        cls._initialized = True
        logger.info("DynamoDB успешно инициализирована")
    
    @classmethod
    def create_tables(cls):
        """Создаёт таблицы для всех зарегистрированных моделей."""
        if not cls._initialized:
            cls.init_db()
        
        tables_created = 0
        
        for model in cls._models:
            try:
                if not model.exists():
                    model.create_table(read_capacity_units=5, write_capacity_units=5, wait=True)
                    logger.info(f"Создана таблица {model.Meta.table_name}")
                    tables_created += 1
                else:
                    logger.info(f"Таблица {model.Meta.table_name} уже существует")
            except Exception as e:
                logger.error(f"Ошибка при создании таблицы {model.Meta.table_name}: {e}")
        
        return tables_created
    
    @classmethod
    def populate_default_data(cls):
        """Заполняет базу данных начальными данными."""
        if not cls._initialized:
            cls.init_db()
        
        try:
            # Инициализируем карты Таро
            from dynamo_tarot_data import initialize_cards
            initialize_cards()
            
            # Инициализируем промпты OpenAI
            try:
                import importlib.util
                spec = importlib.util.spec_from_file_location("migrate_openai_prompts", "migrate_openai_prompts.py")
                module = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(module)
                module.migrate_prompts()
            except Exception as e:
                logger.warning(f"Не удалось загрузить промпты AI: {e}")
            
            # Инициализируем тексты бота
            from dynamo_bot_texts import populate_bot_texts
            populate_bot_texts()
            
            # Инициализируем кнопки бота
            try:
                from dynamo_buttons import populate_buttons
                populate_buttons()
            except Exception as e:
                logger.warning(f"Не удалось загрузить кнопки бота: {e}")
            
            logger.info("База данных успешно заполнена начальными данными")
            return True
        except Exception as e:
            logger.error(f"Ошибка при заполнении базы данных начальными данными: {e}")
            return False
    
    @classmethod
    def ensure_initialized(cls):
        """Проверяет, что база данных инициализирована и инициализирует при необходимости."""
        if not cls._initialized:
            cls.init_db()
        return cls._initialized


# Экспортируем функции для совместимости с существующим кодом
def init_dynamodb():
    """Legacy функция инициализации для совместимости."""
    DynamoDBManager.init_db()
    return DynamoDBManager.create_tables()


def get_db_manager():
    """Возвращает экземпляр менеджера базы данных."""
    return DynamoDBManager


# Импортируем legacy интерфейсы для совместимости с тестами
from legacy_interfaces import Base, get_db_session, init_db
