"""
Тесты для механизма блокировки двойного запуска бота.
"""
import os
import time
import unittest
from unittest.mock import patch, MagicMock

import bot


class TestBotLock(unittest.TestCase):
    """Тесты для механизма блокировки запуска."""
    
    def setUp(self):
        """Подготовка окружения для тестов."""
        # Путь до тестового лок-файла
        self.lock_file = "/tmp/tarot_bot_test.lock"
        
        # Удаляем файл блокировки, если он существует
        if os.path.exists(self.lock_file):
            os.remove(self.lock_file)
        
        # Патчим путь до лок-файла для тестов
        self.lock_path_patcher = patch('bot.LOCK_FILE', self.lock_file)
        self.lock_path_patcher.start()
        
        # Патчим функции, чтобы избежать реального взаимодействия с внешними системами
        self.patches = [
            patch('bot.create_bot_application', return_value=MagicMock()),
            patch('bot.BOT_TOKEN', "test_token"),
            patch('signal.signal'),
            patch('bot.ApplicationBuilder'),
            patch('bot.set_bot_commands'),
        ]
        for p in self.patches:
            p.start()
        
        # Патчим запуск приложения
        self.mock_app = MagicMock()
        self.run_polling_patcher = patch.object(self.mock_app, 'run_polling')
        self.run_polling_mock = self.run_polling_patcher.start()
    
    def tearDown(self):
        """Очистка после тестов."""
        # Останавливаем все патчи
        self.lock_path_patcher.stop()
        self.run_polling_patcher.stop()
        for p in self.patches:
            p.stop()
        
        # Удаляем файл блокировки, если он существует
        if os.path.exists(self.lock_file):
            os.remove(self.lock_file)
    
    def test_double_run_prevention(self):
        """Проверка, что второй запуск бота предотвращается."""
        # Создаем файл блокировки
        with open(self.lock_file, 'w') as f:
            f.write(str(time.time()))
        
        # Пытаемся запустить бота
        with patch('bot.logger') as mock_logger:
            bot.run_bot()
            
            # Проверяем, что было выведено предупреждение о том, что бот уже запущен
            warning_found = False
            for call in mock_logger.warning.call_args_list:
                if "Bot instance is already running" in str(call):
                    warning_found = True
                    break
            self.assertTrue(warning_found, "No warning about already running bot instance")
    
    def test_stale_lock_removal(self):
        """Проверка удаления устаревшего лок-файла."""
        # Создаем старый файл блокировки (возрастом 61 секунда)
        with open(self.lock_file, 'w') as f:
            f.write(str(time.time() - 61))
        
        # Пытаемся запустить бота
        with patch('bot.logger') as mock_logger:
            with patch.object(bot, 'Application'):
                bot.run_bot()
            
            # Проверяем, что было выведено сообщение о устаревшем файле
            info_found = False
            for call in mock_logger.info.call_args_list:
                if "Found stale lock file" in str(call):
                    info_found = True
                    break
            self.assertTrue(info_found, "No info about stale lock file")
        
        # Проверяем, что лок-файл существует (был перезаписан)
        self.assertTrue(os.path.exists(self.lock_file), "Lock file does not exist")