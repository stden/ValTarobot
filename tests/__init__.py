"""
Инициализация тестового окружения.
"""

import os
import sys

# Добавляем родительскую директорию в путь поиска
parent_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if parent_dir not in sys.path:
    sys.path.insert(0, parent_dir)

# Настраиваем переменные окружения для тестов
os.environ.setdefault('ENVIRONMENT', 'test')
os.environ.setdefault('AWS_REGION', 'eu-north-1')
os.environ.setdefault('AWS_ACCESS_KEY_ID', 'test')
os.environ.setdefault('AWS_SECRET_ACCESS_KEY', 'test')
os.environ.setdefault('TABLE_PREFIX', 'Test-')

# Не импортируем test_setup напрямую, чтобы избежать циклических импортов
# pytest сам найдет и загрузит test_setup.py когда это понадобится
