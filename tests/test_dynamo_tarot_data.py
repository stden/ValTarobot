"""
Тесты для функций работы с данными карт Таро в DynamoDB.
"""
import json
import os
import unittest
from unittest.mock import patch, MagicMock, PropertyMock

import pytest
from moto import dynamodb

from dynamo_models import CardModel, UserModel, ReadingModel
from dynamo_tarot_data import (
    initialize_cards,
    get_card_by_id,
    get_random_card,
    get_daily_card,
    register_user
)


class TestDynamoTarotData(unittest.TestCase):
    """Тесты для функций работы с данными карт Таро в DynamoDB."""

    def setUp(self):
        """Подготовка тестов."""
        # Настраиваем окружение для тестов
        os.environ["AWS_DEFAULT_REGION"] = "us-east-1"
        os.environ["AWS_ACCESS_KEY_ID"] = "testing"
        os.environ["AWS_SECRET_ACCESS_KEY"] = "testing"
        
        # Подготовка мока DynamoDB
        self.mock_dynamodb = dynamodb.mock_dynamodb()
        
        # Тестовые данные карт Таро
        self.test_cards = [
            {
                "id": 1,
                "name": "Шут",
                "description": "Карта новых начинаний",
                "upright_meaning": "Начало пути, спонтанность",
                "reversed_meaning": "Безрассудство, риск",
                "image_url": None
            },
            {
                "id": 2,
                "name": "Маг",
                "description": "Карта мастерства и силы воли",
                "upright_meaning": "Сила воли, мастерство",
                "reversed_meaning": "Манипуляции, неуверенность",
                "image_url": None
            }
        ]
    
    @patch('dynamo_tarot_data.CardModel')
    def test_initialize_cards_success(self, mock_card_model):
        """Тест успешной инициализации карт."""
        # Настраиваем моки для имитации базы данных с картами
        mock_card_model.exists.return_value = True
        mock_card_model.count.return_value = 78
        mock_card_model.scan.return_value = [MagicMock()]
        
        # Вызываем функцию инициализации
        result = initialize_cards()
        
        # Проверяем результат
        self.assertTrue(result)
        mock_card_model.exists.assert_called_once()
        mock_card_model.count.assert_called_once()
    
    @patch('dynamo_tarot_data.CardModel')
    def test_initialize_cards_no_cards(self, mock_card_model):
        """Тест инициализации, когда карты отсутствуют."""
        # Настраиваем моки для имитации пустой базы данных
        mock_card_model.exists.return_value = True
        mock_card_model.scan.return_value = []
        
        # Вызываем функцию инициализации
        result = initialize_cards()
        
        # Проверяем результат
        self.assertFalse(result)
    
    @patch('dynamo_tarot_data.CardModel')
    def test_get_card_by_id_success(self, mock_card_model):
        """Тест успешного получения карты по ID."""
        # Создаем мок объект карты
        mock_card = MagicMock()
        mock_card.id = 1
        mock_card.name = "Шут"
        mock_card.description = "Карта новых начинаний"
        mock_card.upright_meaning = "Начало пути, спонтанность"
        mock_card.reversed_meaning = "Безрассудство, риск"
        mock_card.image_url = None
        
        # Настраиваем мок для метода get
        mock_card_model.get.return_value = mock_card
        
        # Вызываем функцию получения карты
        card = get_card_by_id(1)
        
        # Проверяем результат
        self.assertEqual(card['id'], 1)
        self.assertEqual(card['name'], "Шут")
        mock_card_model.get.assert_called_once_with(1)
    
    @patch('dynamo_tarot_data.CardModel')
    def test_get_card_by_id_not_found(self, mock_card_model):
        """Тест получения несуществующей карты."""
        # Настраиваем мок для имитации отсутствующей карты
        mock_card_model.get.side_effect = CardModel.DoesNotExist()
        
        # Вызываем функцию получения карты
        card = get_card_by_id(999)
        
        # Проверяем результат
        self.assertIsNone(card)
        mock_card_model.get.assert_called_once_with(999)
    
    @patch('dynamo_tarot_data.CardModel')
    def test_get_random_card(self, mock_card_model):
        """Тест получения случайной карты."""
        # Создаем мок объекты карт
        mock_card1 = MagicMock()
        mock_card1.id = 1
        mock_card1.name = "Шут"
        mock_card1.description = "Карта новых начинаний"
        mock_card1.upright_meaning = "Начало пути, спонтанность"
        mock_card1.reversed_meaning = "Безрассудство, риск"
        mock_card1.image_url = None
        
        mock_card2 = MagicMock()
        mock_card2.id = 2
        mock_card2.name = "Маг"
        mock_card2.description = "Карта мастерства"
        mock_card2.upright_meaning = "Сила воли, мастерство"
        mock_card2.reversed_meaning = "Манипуляции, неуверенность"
        mock_card2.image_url = None
        
        # Настраиваем мок для сканирования
        mock_card_model.scan.return_value = [mock_card1, mock_card2]
        
        # Вызываем функцию получения случайной карты
        card, is_reversed = get_random_card()
        
        # Проверяем результат
        self.assertIn(card['id'], [1, 2])
        self.assertIn(card['name'], ["Шут", "Маг"])
        self.assertIsInstance(is_reversed, bool)
        mock_card_model.scan.assert_called_once()
    
    @patch('dynamo_tarot_data.CardModel')
    def test_get_random_card_fallback(self, mock_card_model):
        """Тест получения случайной карты с запасным вариантом."""
        # Настраиваем мок для имитации ошибки сканирования
        mock_card_model.scan.side_effect = Exception("Test exception")
        mock_card_model.get.side_effect = Exception("Test exception")
        
        # Вызываем функцию получения случайной карты
        card, is_reversed = get_random_card()
        
        # Проверяем результат - должен вернуться запасной вариант (Шут)
        self.assertEqual(card['id'], 1)
        self.assertEqual(card['name'], "Шут")
        self.assertIsInstance(is_reversed, bool)
    
    @patch('dynamo_tarot_data.ReadingModel')
    @patch('dynamo_tarot_data.get_random_card')
    @patch('dynamo_tarot_data.UserModel')
    def test_get_daily_card_success(self, mock_user_model, mock_get_random_card, mock_reading_model):
        """Тест успешного получения ежедневной карты."""
        # Создаем мок объект пользователя
        mock_user = MagicMock()
        mock_user.can_read_daily = True
        
        # Настраиваем мок для получения пользователя
        mock_user_model.get.return_value = mock_user
        
        # Настраиваем мок для получения случайной карты
        mock_get_random_card.return_value = (
            {
                'id': 1,
                'name': "Шут",
                'description': "Карта новых начинаний",
                'upright_meaning': "Начало пути, спонтанность",
                'reversed_meaning': "Безрассудство, риск",
                'image_url': None
            },
            False
        )
        
        # Настраиваем мок для создания чтения
        mock_reading = MagicMock()
        mock_reading.id = "test-reading-id"
        mock_reading.timestamp = 1617234567
        mock_reading_model.create_reading.return_value = mock_reading
        
        # Вызываем функцию получения ежедневной карты
        result = get_daily_card(12345)
        
        # Проверяем результат
        self.assertIsNotNone(result)
        self.assertEqual(result['card']['name'], "Шут")
        self.assertEqual(result['is_reversed'], False)
        self.assertEqual(result['reading_id'], "test-reading-id")
        
        mock_user_model.get.assert_called_once_with(12345)
        mock_get_random_card.assert_called_once()
        mock_reading_model.create_reading.assert_called_once()
        
        # Проверяем обновление даты последнего чтения
        self.assertEqual(mock_user.last_reading_date, 1617234567)
        mock_user.save.assert_called_once()
    
    @patch('dynamo_tarot_data.UserModel')
    def test_get_daily_card_already_read(self, mock_user_model):
        """Тест получения ежедневной карты, когда пользователь уже получал карту сегодня."""
        # Создаем мок объект пользователя
        mock_user = MagicMock()
        mock_user.can_read_daily = False
        mock_user.last_reading_date = 1617234567
        
        # Настраиваем мок для получения пользователя
        mock_user_model.get.return_value = mock_user
        
        # Вызываем функцию получения ежедневной карты
        result = get_daily_card(12345)
        
        # Проверяем результат
        self.assertIsNone(result)
        mock_user_model.get.assert_called_once_with(12345)
    
    @patch('dynamo_tarot_data.UserModel')
    def test_register_user_success(self, mock_user_model):
        """Тест успешной регистрации пользователя."""
        # Настраиваем мок для метода get_or_create
        mock_user_model.get_or_create.return_value = MagicMock()
        
        # Вызываем функцию регистрации пользователя
        result = register_user(
            telegram_id=12345,
            username="test_user",
            first_name="Тест",
            last_name="Тестович"
        )
        
        # Проверяем результат
        self.assertTrue(result)
        mock_user_model.get_or_create.assert_called_once_with(
            telegram_id=12345,
            username="test_user",
            first_name="Тест",
            last_name="Тестович"
        )
    
    @patch('dynamo_tarot_data.UserModel')
    def test_register_user_error(self, mock_user_model):
        """Тест регистрации пользователя с ошибкой."""
        # Настраиваем мок для имитации ошибки
        mock_user_model.get_or_create.side_effect = Exception("Test exception")
        
        # Вызываем функцию регистрации пользователя
        result = register_user(
            telegram_id=12345,
            username="test_user"
        )
        
        # Проверяем результат
        self.assertFalse(result)
        mock_user_model.get_or_create.assert_called_once()


if __name__ == '__main__':
    unittest.main()