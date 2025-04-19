"""
Mock AWS setup для тестирования.
Имитирует подключение к AWS без реальных запросов к сервисам.
"""

import sys
from unittest.mock import MagicMock

def setup_mock_aws():
    """Настраивает mock-объекты для AWS сервисов."""
    
    # Mock для pynamodb.models
    mock_model = MagicMock()
    mock_model.Model = MagicMock
    sys.modules['pynamodb.models'] = mock_model
    
    # Mock для pynamodb.attributes
    mock_attrs = MagicMock()
    sys.modules['pynamodb.attributes'] = mock_attrs
    
    # Mock для pynamodb
    mock_pynamodb = MagicMock()
    sys.modules['pynamodb'] = mock_pynamodb
    sys.modules['pynamodb.connection'] = MagicMock()
    sys.modules['pynamodb.connection.base'] = MagicMock()
    sys.modules['pynamodb.constants'] = MagicMock()
    sys.modules['pynamodb.indexes'] = MagicMock()
    sys.modules['pynamodb.exceptions'] = MagicMock()
    
    # Mock для botocore
    mock_botocore = MagicMock()
    mock_botocore.exceptions = MagicMock()
    mock_botocore.exceptions.ClientError = Exception
    sys.modules['botocore'] = mock_botocore
    sys.modules['botocore.client'] = MagicMock()
    sys.modules['botocore.config'] = MagicMock()
    sys.modules['botocore.session'] = MagicMock()
    sys.modules['botocore.exceptions'] = mock_botocore.exceptions
    
    # Mock для boto3
    mock_boto3 = MagicMock()
    
    # Mock для клиента DynamoDB
    mock_dynamodb = MagicMock()
    mock_dynamodb.list_tables = MagicMock(return_value={'TableNames': []})
    mock_dynamodb.describe_table = MagicMock(return_value={'Table': {'TableStatus': 'ACTIVE'}})
    mock_dynamodb.create_table = MagicMock(return_value={'TableDescription': {'TableStatus': 'CREATING'}})
    
    # Mock для ресурса DynamoDB
    mock_dynamodb_resource = MagicMock()
    
    # Mock таблицы  
    mock_table = MagicMock()
    mock_table.table_status = 'ACTIVE'
    mock_table.put_item = MagicMock()
    mock_table.get_item = MagicMock(return_value={'Item': {}})
    mock_table.scan = MagicMock(return_value={'Items': []})
    
    # Mock Table class
    Table = MagicMock(return_value=mock_table)
    mock_dynamodb_resource.Table = Table
    
    # Mock boto3.client and boto3.resource
    mock_boto3.client = MagicMock(return_value=mock_dynamodb)
    mock_boto3.resource = MagicMock(return_value=mock_dynamodb_resource)
    
    # Mock boto3.setup_default_session
    mock_boto3.setup_default_session = MagicMock()
    
    # Mock boto3.Session
    mock_session = MagicMock()
    mock_session.client = MagicMock(return_value=mock_dynamodb)
    mock_session.resource = MagicMock(return_value=mock_dynamodb_resource)
    mock_boto3.Session = MagicMock(return_value=mock_session)
    
    # Mock boto3 exceptions
    mock_boto3.exceptions = MagicMock()
    mock_boto3.exceptions.ClientError = Exception
    mock_boto3.exceptions.NoCredentialsError = Exception
    
    # Заменяем реальный boto3 на mock
    sys.modules['boto3'] = mock_boto3
    sys.modules['boto3.dynamodb'] = MagicMock()
    sys.modules['boto3.dynamodb.types'] = MagicMock()
    
    # Mock TypeDeserializer и TypeSerializer
    mock_type_deserializer = MagicMock()
    mock_type_serializer = MagicMock()
    sys.modules['boto3.dynamodb.types'].TypeDeserializer = mock_type_deserializer
    sys.modules['boto3.dynamodb.types'].TypeSerializer = mock_type_serializer
    
    # Mock moto для тестов, которые его используют
    try:
        import moto
    except ImportError:
        # Если moto не установлен, создаем mock
        mock_moto = MagicMock()
        sys.modules['moto'] = mock_moto
        sys.modules['moto.dynamodb'] = MagicMock()
    
    # Mock для stripe
    mock_stripe = MagicMock()
    sys.modules['stripe'] = mock_stripe

# Автоматически настраиваем mock при импорте
setup_mock_aws()
