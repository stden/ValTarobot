"""
Инициализация тестового окружения для сервисов.
"""

import os
import sys

# Добавляем корневую директорию проекта в путь поиска
root_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if root_dir not in sys.path:
    sys.path.insert(0, root_dir)

# Импортируем setup для тестов
import test_setup
