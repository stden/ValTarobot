"""
Тесты для модуля DynamoDB моделей (dynamo_models.py).
"""
import datetime
import unittest
from unittest.mock import patch, MagicMock

from dynamo_models import (init_dynamodb, CardModel, UserModel, BotTextModel, ButtonModel, OpenAIPromptModel,
                           PaymentModel)


# Используем обычные моки вместо moto
# from moto.dynamodb import mock_dynamodb


class TestDynamoModels(unittest.TestCase):
    """Тесты для модуля DynamoDB моделей."""

    def setUp(self):
        """Подготовка тестов."""
        # Настраиваем окружение для тестов
        self.patcher = patch('dynamo_models.os')
        self.mock_os = self.patcher.start()
        self.mock_os.environ = {
            'AWS_DEFAULT_REGION': 'us-east-1',
            'AWS_ACCESS_KEY_ID': 'testing',
            'AWS_SECRET_ACCESS_KEY': 'testing',
        }

    def tearDown(self):
        """Очистка после тестов."""
        self.patcher.stop()

    @patch('dynamo_models.os')
    @patch('dynamo_models.boto3')
    def test_init_dynamodb(self, mock_boto3, mock_os):
        """Тест инициализации DynamoDB."""
        # Настраиваем моки
        mock_os.environ = {
            'AWS_DEFAULT_REGION': 'us-east-1',
            'AWS_ACCESS_KEY_ID': 'testing',
            'AWS_SECRET_ACCESS_KEY': 'testing',
        }
        mock_dynamodb = MagicMock()
        mock_boto3.resource.return_value = mock_dynamodb

        # Вызываем функцию инициализации
        init_dynamodb()

        # Проверяем, что boto3.resource был вызван с правильными параметрами
        mock_boto3.resource.assert_called_once_with(
            'dynamodb',
            region_name='eu-north-1',
            endpoint_url=None,
            aws_access_key_id='testing',
            aws_secret_access_key='testing')

    @patch('dynamo_models.CardModel.create_table')
    def test_card_model_table_name(self, mock_create_table):
        """Тест имени таблицы модели карты."""
        # Проверяем, что имя таблицы установлено правильно
        self.assertEqual(CardModel.Meta.table_name, 'Tarot-Cards')

    @patch('dynamo_models.CardModel.create_table')
    def test_card_model_attributes(self, mock_create_table):
        """Тест атрибутов модели карты."""
        # Создаем экземпляр модели
        card = CardModel(id=1,
                         name="Шут",
                         description="Карта новых начинаний",
                         upright_meaning="Начало пути, спонтанность",
                         reversed_meaning="Безрассудство, риск",
                         image_url=None)

        # Проверяем атрибуты
        self.assertEqual(card.id, 1)
        self.assertEqual(card.name, "Шут")
        self.assertEqual(card.description, "Карта новых начинаний")
        self.assertEqual(card.upright_meaning, "Начало пути, спонтанность")
        self.assertEqual(card.reversed_meaning, "Безрассудство, риск")
        self.assertIsNone(card.image_url)

    @patch('dynamo_models.UserModel.create_table')
    def test_user_model_table_name(self, mock_create_table):
        """Тест имени таблицы модели пользователя."""
        # Проверяем, что имя таблицы установлено правильно
        self.assertEqual(UserModel.Meta.table_name, 'Tarot-Users')

    @patch('dynamo_models.UserModel.create_table')
    def test_user_model_attributes(self, mock_create_table):
        """Тест атрибутов модели пользователя."""
        # Создаем экземпляр модели
        now = int(datetime.datetime.now().timestamp())
        user = UserModel(telegram_id=12345,
                         username="test_user",
                         first_name="Test",
                         last_name="User",
                         last_reading_date=now,
                         name="Test User",
                         gender="male",
                         onboarding_completed=True)

        # Проверяем атрибуты
        self.assertEqual(user.telegram_id, 12345)
        self.assertEqual(user.username, "test_user")
        self.assertEqual(user.first_name, "Test")
        self.assertEqual(user.last_name, "User")
        self.assertEqual(user.last_reading_date, now)
        self.assertEqual(user.name, "Test User")
        self.assertEqual(user.gender, "male")
        self.assertTrue(user.onboarding_completed)

    @patch('dynamo_models.UserModel.create_table')
    @patch('dynamo_models.UserModel.save')
    def test_user_model_get_or_create(self, mock_save, mock_create_table):
        """Тест метода get_or_create модели пользователя."""
        # Настраиваем мок для метода get
        with patch('dynamo_models.UserModel.get',
                   side_effect=UserModel.DoesNotExist):
            # Вызываем метод get_or_create
            user = UserModel.get_or_create(telegram_id=12345,
                                           username="test_user",
                                           first_name="Test",
                                           last_name="User")

            # Проверяем атрибуты созданного пользователя
            self.assertEqual(user.telegram_id, 12345)
            self.assertEqual(user.username, "test_user")
            self.assertEqual(user.first_name, "Test")
            self.assertEqual(user.last_name, "User")
            mock_save.assert_called_once()

    @patch('dynamo_models.BotTextModel.create_table')
    def test_bot_text_model_table_name(self, mock_create_table):
        """Тест имени таблицы модели текста бота."""
        # Проверяем, что имя таблицы установлено правильно
        self.assertEqual(BotTextModel.Meta.table_name, 'Tarot-BotTexts')

    @patch('dynamo_models.BotTextModel.create_table')
    def test_bot_text_model_attributes(self, mock_create_table):
        """Тест атрибутов модели текста бота."""
        # Создаем экземпляр модели
        text = BotTextModel(key="welcome",
                            text="Привет, я Таро-бот!",
                            description="Приветственное сообщение")

        # Проверяем атрибуты
        self.assertEqual(text.key, "welcome")
        self.assertEqual(text.text, "Привет, я Таро-бот!")
        self.assertEqual(text.description, "Приветственное сообщение")

    @patch('dynamo_models.ButtonModel.create_table')
    def test_button_model_table_name(self, mock_create_table):
        """Тест имени таблицы модели кнопки."""
        # Проверяем, что имя таблицы установлено правильно
        self.assertEqual(ButtonModel.Meta.table_name, 'Tarot-Buttons')

    @patch('dynamo_models.ButtonModel.create_table')
    def test_button_model_attributes(self, mock_create_table):
        """Тест атрибутов модели кнопки."""
        # Создаем экземпляр модели
        button = ButtonModel(key="get_daily",
                             text="Получить карту дня",
                             description="Кнопка для получения карты дня",
                             is_visible=True)

        # Проверяем атрибуты
        self.assertEqual(button.key, "get_daily")
        self.assertEqual(button.text, "Получить карту дня")
        self.assertEqual(button.description, "Кнопка для получения карты дня")
        self.assertTrue(button.is_visible)

    @patch('dynamo_models.OpenAIPromptModel.create_table')
    def test_openai_prompt_model_table_name(self, mock_create_table):
        """Тест имени таблицы модели промпта OpenAI."""
        # Проверяем, что имя таблицы установлено правильно
        self.assertEqual(OpenAIPromptModel.Meta.table_name,
                         'Tarot-OpenAIPrompts')

    @patch('dynamo_models.OpenAIPromptModel.create_table')
    def test_openai_prompt_model_attributes(self, mock_create_table):
        """Тест атрибутов модели промпта OpenAI."""
        # Создаем экземпляр модели
        prompt = OpenAIPromptModel(
            key="daily_card",
            prompt="Интерпретируй эту карту: {card_name}",
            description="Промпт для интерпретации карты дня")

        # Проверяем атрибуты
        self.assertEqual(prompt.key, "daily_card")
        self.assertEqual(prompt.prompt, "Интерпретируй эту карту: {card_name}")
        self.assertEqual(prompt.description,
                         "Промпт для интерпретации карты дня")

    @patch('dynamo_models.PaymentModel.create_table')
    def test_payment_model_table_name(self, mock_create_table):
        """Тест имени таблицы модели платежа."""
        # Проверяем, что имя таблицы установлено правильно
        self.assertEqual(PaymentModel.Meta.table_name, 'Tarot-Payments')

    @patch('dynamo_models.PaymentModel.create_table')
    def test_payment_model_attributes(self, mock_create_table):
        """Тест атрибутов модели платежа."""
        # Текущее время
        now = int(datetime.datetime.now().timestamp())

        # Создаем экземпляр модели
        payment = PaymentModel(payment_id="pay_12345",
                               telegram_id=12345,
                               amount=100,
                               currency="RUB",
                               status="pending",
                               created_at=now,
                               updated_at=now,
                               payment_data={"stripe_id": "pi_12345"})

        # Проверяем атрибуты
        self.assertEqual(payment.payment_id, "pay_12345")
        self.assertEqual(payment.telegram_id, 12345)
        self.assertEqual(payment.amount, 100)
        self.assertEqual(payment.currency, "RUB")
        self.assertEqual(payment.status, "pending")
        self.assertEqual(payment.created_at, now)
        self.assertEqual(payment.updated_at, now)
        self.assertEqual(payment.payment_data, {"stripe_id": "pi_12345"})


if __name__ == '__main__':
    unittest.main()
