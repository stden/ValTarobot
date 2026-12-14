"""
Конфигурация логирования для проекта.
"""
import logging
import os
import sys

def setup_logging(level=None, log_file=None):
    """
    Настраивает логирование для проекта.
    
    Args:
        level: Уровень логирования (по умолчанию INFO для продакшн и DEBUG для тестов)
        log_file: Путь к файлу логов (если None, логирование только в stdout)
    """
    # Определяем уровень логирования на основе окружения
    if level is None:
        env = os.environ.get('ENVIRONMENT', 'dev').lower()
        if env == 'prod' or env == 'production':
            level = logging.INFO
        elif env == 'test':
            level = logging.DEBUG
        else:  # dev, development, etc.
            level = logging.DEBUG
    
    # Базовая конфигурация
    log_format = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    logging.basicConfig(
        level=level,
        format=log_format,
        handlers=[logging.StreamHandler(sys.stdout)]
    )
    
    # Если указан файл для логирования, добавляем FileHandler
    if log_file:
        file_handler = logging.FileHandler(log_file)
        file_handler.setFormatter(logging.Formatter(log_format))
        logging.getLogger().addHandler(file_handler)
    
    # Настраиваем уровни логирования для сторонних библиотек
    logging.getLogger('boto3').setLevel(logging.WARNING)
    logging.getLogger('botocore').setLevel(logging.WARNING)
    logging.getLogger('urllib3').setLevel(logging.WARNING)
    logging.getLogger('pynamodb').setLevel(logging.WARNING)
    
    # Возвращаем корневой логгер
    return logging.getLogger()

# Создаем глобальный логгер для использования в модулях
logger = setup_logging()
