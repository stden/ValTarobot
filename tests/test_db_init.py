"""
Тесты для проверки функциональности инициализации базы данных.
"""
import unittest
from unittest.mock import patch, MagicMock
import logging

from db import init_db


class TestDbInit(unittest.TestCase):
    """Тесты для функции инициализации базы данных."""
    
    def setUp(self):
        """Подготовка окружения для тестов."""
        # Настройка логгера для тестов
        self.logger_patcher = patch('db.logger')
        self.mock_logger = self.logger_patcher.start()
        
        # Мокируем инспектор SQLAlchemy
        self.inspector_patcher = patch('sqlalchemy.engine.reflection.Inspector')
        self.mock_inspector = self.inspector_patcher.start()
        self.mock_inspector_instance = MagicMock()
        self.mock_inspector.from_engine.return_value = self.mock_inspector_instance
        
        # Мокируем метаданные Base
        self.base_metadata_patcher = patch('db.Base.metadata')
        self.mock_metadata = self.base_metadata_patcher.start()
        
        # Мокируем engine
        self.engine_patcher = patch('db.engine')
        self.mock_engine = self.engine_patcher.start()
    
    def tearDown(self):
        """Очистка после тестов."""
        self.logger_patcher.stop()
        self.inspector_patcher.stop()
        self.base_metadata_patcher.stop()
        self.engine_patcher.stop()
    
    def test_all_tables_exist(self):
        """Тест случая, когда все таблицы уже существуют."""
        # Настраиваем мок-объекты для имитации существующих таблиц
        mock_table1 = MagicMock()
        mock_table1.name = "table1"
        mock_table2 = MagicMock()
        mock_table2.name = "table2"
        
        self.mock_metadata.sorted_tables = [mock_table1, mock_table2]
        self.mock_inspector_instance.get_table_names.return_value = ["table1", "table2"]
        
        # Вызываем тестируемую функцию
        init_db()
        
        # Проверяем, что не было создано никаких таблиц
        for table in self.mock_metadata.sorted_tables:
            table.create.assert_not_called()
        
        # Проверяем, что был вызван правильный лог
        self.mock_logger.info.assert_any_call("All database tables already exist, skipping creation")
    
    def test_new_tables_created(self):
        """Тест создания новых таблиц, которых еще нет в БД."""
        # Настраиваем мок-объекты для имитации новых таблиц
        mock_table1 = MagicMock()
        mock_table1.name = "table1"
        mock_table2 = MagicMock()
        mock_table2.name = "table2"
        mock_table3 = MagicMock()
        mock_table3.name = "table3"
        
        self.mock_metadata.sorted_tables = [mock_table1, mock_table2, mock_table3]
        self.mock_inspector_instance.get_table_names.return_value = ["table1"]
        
        # Вызываем тестируемую функцию
        init_db()
        
        # Проверяем, что были созданы только новые таблицы
        mock_table1.create.assert_not_called()
        mock_table2.create.assert_called_once_with(bind=self.mock_engine)
        mock_table3.create.assert_called_once_with(bind=self.mock_engine)
        
        # Проверяем, что был вызван правильный лог
        self.mock_logger.info.assert_any_call("Created 2 new tables: table2, table3")
    
    def test_error_handling(self):
        """Тест обработки ошибок при инициализации."""
        # Имитируем ошибку при получении списка таблиц
        self.mock_inspector_instance.get_table_names.side_effect = Exception("Test error")
        
        # Вызываем тестируемую функцию и проверяем, что исключение обрабатывается
        with self.assertRaises(Exception):
            init_db()
        
        # Проверяем, что ошибка была залогирована
        self.mock_logger.error.assert_called_once()


if __name__ == '__main__':
    unittest.main()