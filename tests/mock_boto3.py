"""
Мок-модуль для boto3 и DynamoDB, используемый в тестах.
Этот модуль предотвращает реальные вызовы к AWS при запуске тестов.
"""
from unittest.mock import MagicMock, patch
import sys
import os

# Мок для boto3
mock_boto3 = MagicMock()
mock_boto3.client.return_value = MagicMock()
mock_boto3.resource.return_value = MagicMock()

# Мок для aws_key
mock_aws_key = MagicMock()

# Замена реальных модулей на моки
sys.modules['boto3'] = mock_boto3
sys.modules['aws_key'] = mock_aws_key

# Устанавливаем переменные окружения для тестирования
os.environ.setdefault('AWS_DEFAULT_REGION', 'us-east-1')
os.environ.setdefault('AWS_ACCESS_KEY_ID', 'testing')
os.environ.setdefault('AWS_SECRET_ACCESS_KEY', 'testing')
os.environ.setdefault('DYNAMODB_HOST', '')
os.environ.setdefault('DYNAMODB_PORT', '')

# Имитация ответов DynamoDB
tables = {
    'Tarot-TarotCards': [],
    'Tarot-Users': [],
    'Tarot-Readings': [],
    'Tarot-BotTexts': [],
    'Tarot-Buttons': [],
    'Tarot-Payments': [],
    'Tarot-OpenAIPrompts': [],
    'Tarot-UserMessages': []
}

def setup_dynamodb_mock():
    """Настраивает мок для DynamoDB."""
    # Настройка мока для Table
    table_mock = MagicMock()
    
    # Получаем ресурс DynamoDB
    dynamodb_mock = mock_boto3.resource.return_value
    
    # Настраиваем поведение Table
    dynamodb_mock.Table.side_effect = lambda name: get_table_mock(name)

def get_table_mock(table_name):
    """Возвращает мок для конкретной таблицы."""
    table_mock = MagicMock()
    table_mock.name = table_name
    table_mock.scan.return_value = {'Items': tables.get(table_name, [])}
    return table_mock

# Автоматически настраиваем мок при импорте модуля
setup_dynamodb_mock()