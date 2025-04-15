"""
Тесты для API управления текстами бота.
"""
import unittest
import json
from unittest.mock import patch, MagicMock
from sqlalchemy.orm import Session

from db import get_db_session
from models import BotText
from flask_app import app
from bot_texts import get_text, update_text


class TestBotTextsAPI(unittest.TestCase):
    """Тесты для API текстов бота."""
    
    def setUp(self):
        """Настройка тестового клиента и базы данных."""
        app.config['TESTING'] = True
        self.client = app.test_client()
        
        # Создаем мок-сессию базы данных
        self.session_mock = MagicMock(spec=Session)
        self.get_db_session_patcher = patch('flask_app.get_db_session')
        self.get_db_session_mock = self.get_db_session_patcher.start()
        self.get_db_session_mock.return_value.__enter__.return_value = self.session_mock
        
    def tearDown(self):
        """Очистка после тестов."""
        self.get_db_session_patcher.stop()
    
    def test_get_bot_texts_api(self):
        """Тест получения всех текстов бота."""
        # Настройка мока
        mock_texts = {
            "test_key1": "Тестовый текст 1 😎",
            "test_key2": "Тестовый текст 2 🤣"
        }
        self.session_mock.query.return_value.all.return_value = [
            MagicMock(key="test_key1", text="Тестовый текст 1 😎"),
            MagicMock(key="test_key2", text="Тестовый текст 2 🤣")
        ]
        
        # Мокируем функцию get_all_texts
        with patch('flask_app.get_all_texts', return_value=mock_texts):
            response = self.client.get('/api/bot-texts')
            self.assertEqual(response.status_code, 200)
            data = json.loads(response.data)
            self.assertEqual(data, mock_texts)
    
    def test_get_bot_text_by_id_api(self):
        """Тест получения текста бота по ID."""
        # Настройка мока
        mock_text = MagicMock(
            id=1, 
            key="test_key1", 
            text="Тестовый текст 1 😎",
            description="Описание теста"
        )
        self.session_mock.query.return_value.filter.return_value.first.return_value = mock_text
        
        response = self.client.get('/api/bot-texts/1')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertEqual(data["id"], 1)
        self.assertEqual(data["key"], "test_key1")
        self.assertEqual(data["text"], "Тестовый текст 1 😎")
        self.assertEqual(data["description"], "Описание теста")
    
    def test_get_bot_text_by_id_not_found_api(self):
        """Тест получения несуществующего текста бота по ID."""
        # Настройка мока
        self.session_mock.query.return_value.filter.return_value.first.return_value = None
        
        response = self.client.get('/api/bot-texts/999')
        self.assertEqual(response.status_code, 404)
        data = json.loads(response.data)
        self.assertIn("error", data)
    
    def test_get_bot_text_by_key_api(self):
        """Тест получения текста бота по ключу."""
        # Настройка мока
        mock_text = MagicMock(
            id=1, 
            key="test_key1", 
            text="Тестовый текст 1 😎",
            description="Описание теста"
        )
        self.session_mock.query.return_value.filter.return_value.first.return_value = mock_text
        
        response = self.client.get('/api/bot-texts/key/test_key1')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertEqual(data["id"], 1)
        self.assertEqual(data["key"], "test_key1")
        self.assertEqual(data["text"], "Тестовый текст 1 😎")
        self.assertEqual(data["description"], "Описание теста")
    
    def test_get_bot_text_by_key_not_found_api(self):
        """Тест получения несуществующего текста бота по ключу."""
        # Настройка мока
        self.session_mock.query.return_value.filter.return_value.first.return_value = None
        
        response = self.client.get('/api/bot-texts/key/nonexistent_key')
        self.assertEqual(response.status_code, 404)
        data = json.loads(response.data)
        self.assertIn("error", data)
    
    def test_update_bot_text_by_id_api(self):
        """Тест обновления текста бота по ID."""
        # Настройка мока
        mock_text = MagicMock(
            id=1, 
            key="test_key1", 
            text="Старый текст"
        )
        self.session_mock.query.return_value.filter.return_value.first.return_value = mock_text
        
        # Мокируем функцию update_text
        with patch('flask_app.update_text', return_value=True):
            response = self.client.put(
                '/api/bot-texts/1',
                data=json.dumps({"text": "Новый текст 🔥"}),
                content_type='application/json'
            )
            self.assertEqual(response.status_code, 200)
            data = json.loads(response.data)
            self.assertTrue(data["success"])
    
    def test_update_bot_text_by_id_not_found_api(self):
        """Тест обновления несуществующего текста бота по ID."""
        # Настройка мока
        self.session_mock.query.return_value.filter.return_value.first.return_value = None
        
        response = self.client.put(
            '/api/bot-texts/999',
            data=json.dumps({"text": "Новый текст"}),
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 404)
        data = json.loads(response.data)
        self.assertIn("error", data)
    
    def test_update_bot_text_by_key_api(self):
        """Тест обновления текста бота по ключу."""
        # Настройка мока
        mock_text = MagicMock(
            id=1, 
            key="test_key1", 
            text="Старый текст"
        )
        self.session_mock.query.return_value.filter.return_value.first.return_value = mock_text
        
        # Мокируем функцию update_text
        with patch('flask_app.update_text', return_value=True):
            response = self.client.put(
                '/api/bot-texts/key/test_key1',
                data=json.dumps({"text": "Новый текст 🚀"}),
                content_type='application/json'
            )
            self.assertEqual(response.status_code, 200)
            data = json.loads(response.data)
            self.assertTrue(data["success"])
    
    def test_update_bot_text_by_key_not_found_api(self):
        """Тест обновления несуществующего текста бота по ключу."""
        # Настройка мока
        self.session_mock.query.return_value.filter.return_value.first.return_value = None
        
        response = self.client.put(
            '/api/bot-texts/key/nonexistent_key',
            data=json.dumps({"text": "Новый текст"}),
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 404)
        data = json.loads(response.data)
        self.assertIn("error", data)
    
    def test_update_bot_text_invalid_data_api(self):
        """Тест обновления текста бота с неверными данными."""
        response = self.client.put(
            '/api/bot-texts/1',
            data=json.dumps({"wrong_field": "Текст"}),
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 400)
        data = json.loads(response.data)
        self.assertIn("error", data)


if __name__ == '__main__':
    unittest.main()