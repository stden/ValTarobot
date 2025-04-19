"""
Инициализация тестового окружения.
"""

import os
import sys

# Добавляем родительскую директорию в путь поиска
parent_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if parent_dir not in sys.path:
    sys.path.insert(0, parent_dir)

# Импортируем setup для тестов
import test_setup
