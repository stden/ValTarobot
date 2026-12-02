"""
Мок для AWS сессии и связанных с ней объектов.
"""
from unittest.mock import MagicMock

class MockAwsSession:
    """
    Мок для boto3.Session с предопределенными ответами для тестов.
    """
    
    def __init__(self, **kwargs):
        """
        Инициализирует сессию с мок-методами.
        """
        self.client_cache = {}
        self.resource_cache = {}
    
    def client(self, service_name, **kwargs):
        """
        Возвращает мок-клиент для указанного сервиса.
        """
        if service_name in self.client_cache:
            return self.client_cache[service_name]
        
        if service_name == 'dynamodb':
            client = self._create_dynamodb_client()
        elif service_name == 's3':
            client = self._create_s3_client()
        elif service_name == 'sts':
            client = self._create_sts_client()
        else:
            client = MagicMock()
        
        self.client_cache[service_name] = client
        return client
    
    def resource(self, service_name, **kwargs):
        """
        Возвращает мок-ресурс для указанного сервиса.
        """
        if service_name in self.resource_cache:
            return self.resource_cache[service_name]
        
        if service_name == 'dynamodb':
            resource = self._create_dynamodb_resource()
        elif service_name == 's3':
            resource = self._create_s3_resource()
        else:
            resource = MagicMock()
        
        self.resource_cache[service_name] = resource
        return resource
    
    def _create_dynamodb_client(self):
        """
        Создает мок-клиент DynamoDB с предопределенными ответами.
        """
        client = MagicMock()
        
        # Настраиваем ответы методов
        client.list_tables.return_value = {
            'TableNames': [
                'Tarot-TarotCards',
                'Tarot-Users',
                'Tarot-Readings',
                'Tarot-BotTexts',
                'Tarot-Buttons',
                'Tarot-Payments',
                'Tarot-OpenAIPrompts',
                'Tarot-UserMessages'
            ]
        }
        
        client.create_table.return_value = {
            'TableDescription': {
                'TableStatus': 'CREATING'
            }
        }
        
        client.describe_table.return_value = {
            'Table': {
                'TableStatus': 'ACTIVE',
                'KeySchema': [
                    {
                        'AttributeName': 'id',
                        'KeyType': 'HASH'
                    }
                ],
                'AttributeDefinitions': [
                    {
                        'AttributeName': 'id',
                        'AttributeType': 'S'
                    }
                ]
            }
        }
        
        client.get_item.return_value = {
            'Item': {
                'id': {'S': 'test-id'},
                'name': {'S': 'Test Item'}
            }
        }
        
        client.scan.return_value = {
            'Items': [
                {
                    'id': {'S': 'test-id-1'},
                    'name': {'S': 'Test Item 1'}
                },
                {
                    'id': {'S': 'test-id-2'},
                    'name': {'S': 'Test Item 2'}
                }
            ],
            'Count': 2,
            'ScannedCount': 2
        }
        
        client.query.return_value = {
            'Items': [
                {
                    'id': {'S': 'test-id-1'},
                    'name': {'S': 'Test Item 1'}
                }
            ],
            'Count': 1,
            'ScannedCount': 1
        }
        
        return client
    
    def _create_dynamodb_resource(self):
        """
        Создает мок-ресурс DynamoDB с предопределенными ответами.
        """
        resource = MagicMock()
        
        # Настраиваем таблицы
        table = MagicMock()
        table.scan.return_value = {
            'Items': [
                {
                    'id': 'test-id-1',
                    'name': 'Test Item 1'
                },
                {
                    'id': 'test-id-2',
                    'name': 'Test Item 2'
                }
            ],
            'Count': 2,
            'ScannedCount': 2
        }
        
        table.query.return_value = {
            'Items': [
                {
                    'id': 'test-id-1',
                    'name': 'Test Item 1'
                }
            ],
            'Count': 1,
            'ScannedCount': 1
        }
        
        table.get_item.return_value = {
            'Item': {
                'id': 'test-id',
                'name': 'Test Item'
            }
        }
        
        resource.Table.return_value = table
        
        return resource
    
    def _create_s3_client(self):
        """
        Создает мок-клиент S3 с предопределенными ответами.
        """
        client = MagicMock()
        
        client.list_buckets.return_value = {
            'Buckets': [
                {
                    'Name': 'test-bucket-1'
                },
                {
                    'Name': 'test-bucket-2'
                }
            ]
        }
        
        client.get_object.return_value = {
            'Body': MagicMock(read=lambda: b'test content')
        }
        
        return client
    
    def _create_s3_resource(self):
        """
        Создает мок-ресурс S3 с предопределенными ответами.
        """
        resource = MagicMock()
        
        bucket = MagicMock()
        bucket.name = 'test-bucket'
        
        object = MagicMock()
        object.get.return_value = {
            'Body': MagicMock(read=lambda: b'test content')
        }
        
        bucket.objects.all.return_value = [object]
        bucket.Object.return_value = object
        
        resource.Bucket.return_value = bucket
        resource.buckets.all.return_value = [bucket]
        
        return resource
    
    def _create_sts_client(self):
        """
        Создает мок-клиент STS с предопределенными ответами.
        """
        client = MagicMock()
        
        client.get_caller_identity.return_value = {
            'UserId': 'test-user-id',
            'Account': '123456789012',
            'Arn': 'arn:aws:iam::123456789012:user/test-user'
        }
        
        return client
