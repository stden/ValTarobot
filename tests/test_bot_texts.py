"""
Тесты для модуля bot_texts, отвечающего за работу с текстами бота.
"""
import json
import os
import unittest
from unittest.mock import patch, MagicMock, mock_open

import bot_texts
from models import BotText


class TestBotTexts(unittest.TestCase):
    """Тесты для функций модуля bot_texts."""
    
    def setUp(self):
        """Подготовка окружения для тестов."""
        # Мокируем сессию базы данных
        self.session_mock = MagicMock()
        
        # Мокируем DEFAULT_BOT_TEXTS_FILE
        self.default_texts_file_patcher = patch('bot_texts.DEFAULT_BOT_TEXTS_FILE', 'test_default_texts.json')
        self.default_texts_file_patcher.start()
        
        # Мокируем logger
        self.logger_patcher = patch('bot_texts.logger')
        self.mock_logger = self.logger_patcher.start()
    
    def tearDown(self):
        """Очистка после тестов."""
        self.default_texts_file_patcher.stop()
        self.logger_patcher.stop()
    
    def test_load_default_texts(self):
        """Тест загрузки текстов по умолчанию."""
        # Подготавливаем тестовые данные
        test_texts = {
            "start_command": "Привет! Я бот для таро.",
            "help_command": "Вот как я могу помочь."
        }
        
        # Мокируем проверку существования файла - файл существует
        with patch('os.path.exists', return_value=True):
            # Патчим константу с путем к файлу
            with patch.object(bot_texts, 'DEFAULT_BOT_TEXTS_FILE', 'test_default_texts.json'):
                # Мокируем открытие файла с тестовыми данными
                with patch('builtins.open', mock_open(read_data=json.dumps(test_texts))) as mock_file:
                    result = bot_texts.load_default_texts()
                    
                    # Проверяем результат
                    self.assertEqual(result, test_texts)
                    mock_file.assert_called_with('test_default_texts.json', 'r', encoding='utf-8')
    
    def test_load_default_texts_file_not_exists(self):
        """Тест создания файла с текстами, если он не существует."""
        # Мокируем проверку существования файла - файл не существует
        with patch('os.path.exists', return_value=False):
            # Патчим константу с путем к файлу
            with patch.object(bot_texts, 'DEFAULT_BOT_TEXTS_FILE', 'test_default_texts.json'):
                # Мокируем открытие файла для записи
                with patch('builtins.open', mock_open()) as mock_file:
                    # Также подменим функцию json.dump
                    with patch('json.dump') as mock_json_dump:
                        result = bot_texts.load_default_texts()
                        
                        # Проверяем, что файл был открыт для записи
                        mock_file.assert_called_with('test_default_texts.json', 'w', encoding='utf-8')
                        # Проверяем, что json.dump был вызван
                        mock_json_dump.assert_called_once()
                        # В этой реализации всегда возвращаются default_texts 
                        self.assertIsInstance(result, dict)
    
    def test_populate_bot_texts(self):
        """Тест заполнения базы данных текстами бота."""
        # Подготавливаем тестовые данные
        test_texts = {
            "start_command": "Привет! Я бот для таро.",
            "help_command": "Вот как я могу помочь."
        }
        
        # Мокируем загрузку текстов по умолчанию
        with patch('bot_texts.load_default_texts', return_value=test_texts):
            # Мокируем запрос к базе данных
            self.session_mock.query.return_value.filter_by.return_value.first.return_value = None
            
            # Вызываем тестируемую функцию
            bot_texts.populate_bot_texts(self.session_mock)
            
            # Проверяем, что тексты были добавлены в базу данных
            self.assertEqual(self.session_mock.add.call_count, 2)
            self.session_mock.commit.assert_called_once()
    
    def test_populate_bot_texts_existing(self):
        """Тест случая, когда тексты уже существуют в базе данных."""
        # Подготавливаем тестовые данные
        test_texts = {
            "start_command": "Привет! Я бот для таро.",
            "help_command": "Вот как я могу помочь."
        }
        
        # Мокируем загрузку текстов по умолчанию
        with patch('bot_texts.load_default_texts', return_value=test_texts):
            # Мокируем запрос к базе данных - тексты уже существуют
            self.session_mock.query.return_value.filter_by.return_value.first.return_value = MagicMock()
            
            # Вызываем тестируемую функцию
            bot_texts.populate_bot_texts(self.session_mock)
            
            # Проверяем, что тексты не были добавлены в базу данных
            # В новой реализации session.commit() всегда вызывается в конце функции
            self.session_mock.add.assert_not_called()
    
    def test_get_text(self):
        """Тест получения текста из базы данных."""
        # Мокируем запрос к базе данных
        mock_text = MagicMock()
        mock_text.text = "Привет, {username}!"
        self.session_mock.query.return_value.filter_by.return_value.first.return_value = mock_text
        
        # Вызываем тестируемую функцию
        result = bot_texts.get_text(self.session_mock, "greeting", username="Пользователь")
        
        # Проверяем результат
        self.assertEqual(result, "Привет, Пользователь!")
        self.session_mock.query.assert_called_once_with(BotText)
        self.session_mock.query.return_value.filter_by.assert_called_once_with(key="greeting")
    
    def test_get_text_not_found(self):
        """Тест случая, когда текст не найден в базе данных."""
        # Мокируем запрос к базе данных - текст не найден
        self.session_mock.query.return_value.filter_by.return_value.first.return_value = None
        
        # Вызываем тестируемую функцию
        result = bot_texts.get_text(self.session_mock, "nonexistent_key")
        
        # Проверяем результат - должен быть возвращен сообщение об отсутствии текста
        self.assertEqual(result, "[текст не найден: nonexistent_key]")
    
    def test_get_all_texts(self):
        """Тест получения всех текстов из базы данных."""
        # Создаем мок-объекты для текстов
        mock_text1 = MagicMock()
        mock_text1.key = "key1"
        mock_text1.text = "Text 1"
        
        mock_text2 = MagicMock()
        mock_text2.key = "key2"
        mock_text2.text = "Text 2"
        
        # Мокируем запрос к базе данных
        self.session_mock.query.return_value.all.return_value = [mock_text1, mock_text2]
        
        # Вызываем тестируемую функцию
        result = bot_texts.get_all_texts(self.session_mock)
        
        # Проверяем результат
        expected = {
            "key1": "Text 1",
            "key2": "Text 2"
        }
        self.assertEqual(result, expected)
        self.session_mock.query.assert_called_once_with(BotText)
    
    def test_update_text(self):
        """Тест обновления текста в базе данных."""
        # Создаем мок-объект для текста
        mock_text = MagicMock()
        mock_text.text = "Старый текст"
        
        # Мокируем запрос к базе данных
        self.session_mock.query.return_value.filter_by.return_value.first.return_value = mock_text
        
        # Вызываем тестируемую функцию
        result = bot_texts.update_text(self.session_mock, "test_key", "Новый текст")
        
        # Проверяем результат
        self.assertTrue(result)
        self.assertEqual(mock_text.text, "Новый текст")
        self.session_mock.commit.assert_called_once()
    
    def test_update_text_not_found(self):
        """Тест случая, когда обновляемый текст не найден в базе данных."""
        # Мокируем запрос к базе данных - текст не найден
        self.session_mock.query.return_value.filter_by.return_value.first.return_value = None
        
        # Вызываем тестируемую функцию
        result = bot_texts.update_text(self.session_mock, "nonexistent_key", "Новый текст")
        
        # Проверяем результат
        self.assertFalse(result)
        self.session_mock.commit.assert_not_called()


if __name__ == '__main__':
    unittest.main()