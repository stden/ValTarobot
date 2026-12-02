"""
Mocks and fixtures для тестов, которые используют устаревшие модели SQLAlchemy.
"""
import sys
from unittest.mock import MagicMock

import pytest

# Импортируем мок-модели, созданные специально для тестов
from tests.mock_models import Base, Card, User, Reading, ReadingCard, DailyReading, BotText


# Эта функция будет использоваться для патчинга импорта models
def mock_imports():
    """Создаем моки для импортов, чтобы тесты использовали наши мок-модели."""
    # Создаем мок-модуль models с необходимыми подмодулями и классами
    mock_module = MagicMock()

    # Создаем мок для card_model
    mock_card_model = MagicMock()
    mock_card_model.CardModel = MagicMock()
    mock_card_model.CardModel.get_card_by_id = MagicMock(return_value=Card())
    mock_card_model.CardMap = MagicMock()

    # Создаем мок для user_model
    mock_user_model = MagicMock()
    mock_user_model.UserModel = MagicMock()
    mock_user_model.UserModel.get = MagicMock(return_value=User())

    # Создаем мок для reading_model
    mock_reading_model = MagicMock()
    mock_reading_model.ReadingModel = MagicMock()

    # Создаем мок для bot_text_model
    mock_bot_text_model = MagicMock()
    mock_bot_text_model.BotTextModel = MagicMock()

    # Создаем мок для button_model
    mock_button_model = MagicMock()
    mock_button_model.ButtonModel = MagicMock()
    mock_button_model.ButtonModel.create_table = MagicMock(return_value=None)

    # Создаем мок для openai_prompt_model
    mock_openai_prompt_model = MagicMock()
    mock_openai_prompt_model.OpenAIPromptModel = MagicMock()

    # Создаем мок для user_message_model
    mock_user_message_model = MagicMock()
    mock_user_message_model.UserMessageModel = MagicMock()

    # Создаем мок для payment_model
    mock_payment_model = MagicMock()
    mock_payment_model.PaymentModel = MagicMock()

    # Создаем мок для base
    mock_base = MagicMock()
    mock_base.Model = MagicMock()
    mock_base.MapAttribute = MagicMock()
    mock_base.UnicodeAttribute = MagicMock()
    mock_base.NumberAttribute = MagicMock()
    mock_base.UTCDateTimeAttribute = MagicMock()
    mock_base.BooleanAttribute = MagicMock()
    mock_base.ListAttribute = MagicMock()
    mock_base.logger = MagicMock()
    mock_base.REGION = "us-east-1"
    mock_base.TABLE_PREFIX = "Test_"
    mock_base.DYNAMODB_HOST = None

    # Создаем мок для utils
    mock_utils = MagicMock()
    mock_utils.create_tables = MagicMock()
    mock_utils.populate_default_data = MagicMock()
    mock_utils.init_dynamodb = MagicMock()

    # Добавляем подмодули в мок-модуль models
    mock_module.card_model = mock_card_model
    mock_module.user_model = mock_user_model
    mock_module.reading_model = mock_reading_model
    mock_module.bot_text_model = mock_bot_text_model
    mock_module.button_model = mock_button_model
    mock_module.openai_prompt_model = mock_openai_prompt_model
    mock_module.user_message_model = mock_user_message_model
    mock_module.payment_model = mock_payment_model
    mock_module.base = mock_base
    mock_module.utils = mock_utils

    # Добавляем классы и функции в мок-модуль models для обратной совместимости
    mock_module.CardModel = mock_card_model.CardModel
    mock_module.CardMap = mock_card_model.CardMap
    mock_module.UserModel = mock_user_model.UserModel
    mock_module.ReadingModel = mock_reading_model.ReadingModel
    mock_module.BotTextModel = mock_bot_text_model.BotTextModel
    mock_module.ButtonModel = mock_button_model.ButtonModel
    mock_module.OpenAIPromptModel = mock_openai_prompt_model.OpenAIPromptModel
    mock_module.UserMessageModel = mock_user_message_model.UserMessageModel
    mock_module.PaymentModel = mock_payment_model.PaymentModel
    mock_module.create_tables = mock_utils.create_tables
    mock_module.populate_default_data = mock_utils.populate_default_data
    mock_module.init_dynamodb = mock_utils.init_dynamodb

    # Добавляем мок-модуль в sys.modules
    sys.modules['models'] = mock_module
    sys.modules['models.card_model'] = mock_card_model
    sys.modules['models.user_model'] = mock_user_model
    sys.modules['models.reading_model'] = mock_reading_model
    sys.modules['models.bot_text_model'] = mock_bot_text_model
    sys.modules['models.button_model'] = mock_button_model
    sys.modules['models.openai_prompt_model'] = mock_openai_prompt_model
    sys.modules['models.user_message_model'] = mock_user_message_model
    sys.modules['models.payment_model'] = mock_payment_model
    sys.modules['models.base'] = mock_base
    sys.modules['models.utils'] = mock_utils

    # Создаем мок для dynamo_models
    mock_dynamo_models = MagicMock()

    # Создаем более сложный мок для ButtonModel
    button_mock = MagicMock()
    button_mock.is_visible = True

    # Создаем мок для ButtonModel.get
    get_mock = MagicMock(return_value=button_mock)

    # Создаем мок для ButtonModel
    mock_button_model = MagicMock()
    mock_button_model.create_table = MagicMock(return_value=None)
    mock_button_model.get = get_mock
    mock_button_model.exists = MagicMock(return_value=True)

    # Создаем мок для ButtonModel.update_button
    def mock_update_button(button_id, **kwargs):
        if 'is_visible' in kwargs:
            button_mock.is_visible = kwargs['is_visible']
        return True

    mock_button_model.update_button = MagicMock(side_effect=mock_update_button)

    # Создаем мок для ButtonModel.create_button
    def mock_create_button(button_id, text, url=None, category="default", description=None, is_visible=True):
        button_mock.is_visible = is_visible
        return button_mock

    mock_button_model.create_button = MagicMock(side_effect=mock_create_button)

    # Добавляем моки в dynamo_models
    mock_dynamo_models.ButtonModel = mock_button_model
    mock_dynamo_models.CardModel = mock_card_model.CardModel
    mock_dynamo_models.UserModel = mock_user_model.UserModel
    mock_dynamo_models.ReadingModel = mock_reading_model.ReadingModel
    mock_dynamo_models.BotTextModel = mock_bot_text_model.BotTextModel
    mock_dynamo_models.OpenAIPromptModel = mock_openai_prompt_model.OpenAIPromptModel
    mock_dynamo_models.UserMessageModel = mock_user_message_model.UserMessageModel
    mock_dynamo_models.PaymentModel = mock_payment_model.PaymentModel

    # Создаем мок для populate_buttons
    mock_dynamo_models.populate_buttons = MagicMock(return_value=True)

    # Добавляем мок для dynamo_models в sys.modules
    sys.modules['dynamo_models'] = mock_dynamo_models

    # Создаем мок для dynamo_buttons
    mock_dynamo_buttons = MagicMock()
    mock_dynamo_buttons.populate_buttons = MagicMock(return_value=True)
    mock_dynamo_buttons.get_buttons_by_category = MagicMock(return_value=[])

    # Создаем объект с атрибутом is_visible для get_all_buttons
    button_obj = MagicMock()
    button_obj.is_visible = True
    mock_dynamo_buttons.get_all_buttons = MagicMock(return_value=[button_obj])

    # Создаем объект с атрибутом is_visible для get_visible_buttons
    visible_button = MagicMock()
    visible_button.is_visible = True
    mock_dynamo_buttons.get_visible_buttons = MagicMock(return_value=[visible_button])

    mock_dynamo_buttons.update_button = mock_button_model.update_button

    # Создаем мок для create_button, который устанавливает is_visible в соответствии с параметром
    def mock_create_button_func(button_id, text, **kwargs):
        if 'is_visible' in kwargs and not kwargs['is_visible']:
            button_mock.is_visible = False
        return True

    mock_dynamo_buttons.create_button = MagicMock(side_effect=mock_create_button_func)

    # Добавляем мок для dynamo_buttons в sys.modules
    sys.modules['dynamo_buttons'] = mock_dynamo_buttons

    # Создаем более полную структуру моков для moto
    # Основной модуль moto
    mock_module_moto = type('moto', (), {})()
    mock_module_moto.__path__ = []
    mock_module_moto.__name__ = 'moto'
    mock_module_moto.__spec__ = None

    # Создаем mock_dynamodb контекстный менеджер
    class MockDynamoDB:
        def __init__(self):
            pass

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc_val, exc_tb):
            pass

    # Подмодуль moto.dynamodb
    mock_module_moto_dynamodb = type('dynamodb', (), {})()
    mock_module_moto_dynamodb.__path__ = []
    mock_module_moto_dynamodb.__name__ = 'moto.dynamodb'
    mock_module_moto_dynamodb.__spec__ = None
    mock_module_moto_dynamodb.mock_dynamodb = MockDynamoDB
    mock_module_moto.dynamodb = mock_module_moto_dynamodb

    # Подмодуль moto.dynamodb.models
    mock_module_moto_dynamodb_models = type('models', (), {})()
    mock_module_moto_dynamodb_models.__path__ = []
    mock_module_moto_dynamodb_models.__name__ = 'moto.dynamodb.models'
    mock_module_moto_dynamodb_models.__spec__ = None

    # Добавляем dynamodb_backends
    class DynamoDBBackend:
        def __init__(self):
            self.tables = {}

    mock_module_moto_dynamodb_models.dynamodb_backends = {
        'us-east-1': DynamoDBBackend(),
        '123456789012': DynamoDBBackend()  # Добавляем запись для AWS account ID
    }

    mock_module_moto_dynamodb.models = mock_module_moto_dynamodb_models

    # Подмодуль moto.dynamodb.comparisons
    mock_module_moto_dynamodb_comparisons = type('comparisons', (), {})()
    mock_module_moto_dynamodb_comparisons.__path__ = []
    mock_module_moto_dynamodb_comparisons.__name__ = 'moto.dynamodb.comparisons'
    mock_module_moto_dynamodb_comparisons.__spec__ = None
    mock_module_moto_dynamodb.comparisons = mock_module_moto_dynamodb_comparisons

    # Подмодуль moto.dynamodb.models.dynamo_type
    mock_module_moto_dynamodb_models_dynamo_type = type('dynamo_type', (), {})()
    mock_module_moto_dynamodb_models_dynamo_type.__path__ = []
    mock_module_moto_dynamodb_models_dynamo_type.__name__ = 'moto.dynamodb.models.dynamo_type'
    mock_module_moto_dynamodb_models_dynamo_type.__spec__ = None
    mock_module_moto_dynamodb_models.dynamo_type = mock_module_moto_dynamodb_models_dynamo_type

    # Класс Item в moto.dynamodb.models.dynamo_type
    class Item:
        def __init__(self, *args, **kwargs):
            pass

    mock_module_moto_dynamodb_models_dynamo_type.Item = Item

    # Добавляем мок для moto.instance_metadata
    mock_module_moto_instance_metadata = type('instance_metadata', (), {})()
    mock_module_moto_instance_metadata.__path__ = []
    mock_module_moto_instance_metadata.__name__ = 'moto.instance_metadata'
    mock_module_moto_instance_metadata.__spec__ = None

    # Добавляем instance_metadata_backends с правильной структурой
    class InstanceMetadataBackend:
        def __init__(self):
            pass

    # Создаем глобальный бэкенд
    global_backend = InstanceMetadataBackend()

    # Добавляем instance_metadata_backends с правильной структурой
    mock_module_moto_instance_metadata.instance_metadata_backends = {
        'us-east-1': {'global': global_backend},
        '123456789012': {'global': global_backend}  # Добавляем запись для AWS account ID
    }

    # Добавляем DEFAULT_ACCOUNT_ID
    mock_module_moto.DEFAULT_ACCOUNT_ID = '123456789012'

    mock_module_moto.instance_metadata = mock_module_moto_instance_metadata

    # Регистрируем все модули в sys.modules
    sys.modules['moto'] = mock_module_moto
    sys.modules['moto.dynamodb'] = mock_module_moto_dynamodb
    sys.modules['moto.dynamodb.models'] = mock_module_moto_dynamodb_models
    sys.modules['moto.dynamodb.comparisons'] = mock_module_moto_dynamodb_comparisons
    sys.modules['moto.dynamodb.models.dynamo_type'] = mock_module_moto_dynamodb_models_dynamo_type
    sys.modules['moto.instance_metadata'] = mock_module_moto_instance_metadata

    # Создаем более полную структуру моков для boto3
    # Основной модуль boto3
    mock_module_boto3 = type('boto3', (), {})()
    mock_module_boto3.__path__ = []
    mock_module_boto3.__name__ = 'boto3'
    mock_module_boto3.__spec__ = None

    # Создаем мок для boto3.client
    class MockDynamoDBClient:
        def __init__(self, service_name, region_name=None, **kwargs):
            self.service_name = service_name
            self.region_name = region_name or 'us-east-1'
            self.meta = type('meta', (), {'region_name': self.region_name})

        def list_tables(self):
            return {'TableNames': ['MockTable1', 'MockTable2']}

    # Добавляем метод client к boto3
    def mock_client(service_name, region_name=None, **kwargs):
        if service_name == 'dynamodb':
            return MockDynamoDBClient(service_name, region_name, **kwargs)
        return MagicMock()

    mock_module_boto3.client = mock_client

    # Подмодуль boto3.dynamodb
    mock_module_boto3_dynamodb = type('dynamodb', (), {})()
    mock_module_boto3_dynamodb.__path__ = []
    mock_module_boto3_dynamodb.__name__ = 'boto3.dynamodb'
    mock_module_boto3_dynamodb.__spec__ = None
    mock_module_boto3.dynamodb = mock_module_boto3_dynamodb

    # Подмодуль boto3.dynamodb.types
    mock_module_boto3_dynamodb_types = type('types', (), {})()
    mock_module_boto3_dynamodb_types.__path__ = []
    mock_module_boto3_dynamodb_types.__name__ = 'boto3.dynamodb.types'
    mock_module_boto3_dynamodb_types.__spec__ = None
    mock_module_boto3_dynamodb.types = mock_module_boto3_dynamodb_types

    # Добавляем TypeSerializer и TypeDeserializer
    class TypeSerializer:
        def serialize(self, value):
            if isinstance(value, str):
                return {"S": str(value)}
            elif isinstance(value, int) or isinstance(value, float):
                return {"N": str(value)}
            elif isinstance(value, bool):
                return {"BOOL": value}
            elif isinstance(value, list):
                return {"L": [self.serialize(item) for item in value]}
            elif isinstance(value, dict):
                return {"M": {k: self.serialize(v) for k, v in value.items()}}
            elif value is None:
                return {"NULL": True}
            return {"S": str(value)}

    class TypeDeserializer:
        def deserialize(self, value):
            if "S" in value:
                return value["S"]
            elif "N" in value:
                try:
                    return int(value["N"])
                except ValueError:
                    return float(value["N"])
            elif "BOOL" in value:
                return value["BOOL"]
            elif "L" in value:
                return [self.deserialize(item) for item in value["L"]]
            elif "M" in value:
                return {k: self.deserialize(v) for k, v in value["M"].items()}
            elif "NULL" in value:
                return None
            return value

    # Добавляем классы в модуль types
    mock_module_boto3_dynamodb_types.TypeSerializer = TypeSerializer
    mock_module_boto3_dynamodb_types.TypeDeserializer = TypeDeserializer

    # Регистрируем все модули в sys.modules
    sys.modules['boto3'] = mock_module_boto3
    sys.modules['boto3.dynamodb'] = mock_module_boto3_dynamodb
    sys.modules['boto3.dynamodb.types'] = mock_module_boto3_dynamodb_types


@pytest.fixture(scope="session", autouse=True)
def patch_imports():
    """Автоматически вызываемый фикстур, который патчит импорты для всех тестов."""
    mock_imports()
    yield
