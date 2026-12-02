"""
Конфигурация логгирования для тестов.
"""
import logging
import sys

def setup_logging(level=logging.INFO):
    """
    Настраивает логирование для тестов.
    
    Args:
        level: Уровень логирования
    """
    # Настраиваем базовый логгер
    logging.basicConfig(
        level=level,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[logging.StreamHandler(sys.stdout)]
    )
    
    # Отключаем лишние логи от boto3, botocore и других библиотек
    logging.getLogger('boto3').setLevel(logging.WARNING)
    logging.getLogger('botocore').setLevel(logging.WARNING)
    logging.getLogger('urllib3').setLevel(logging.WARNING)
    
    # Возвращаем логгер для тестов
    return logging.getLogger('test')

# Создаем глобальный логгер для использования в тестах
logger = setup_logging()
