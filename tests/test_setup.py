"""
Setup для тестирования без AWS зависимостей.
Должен быть импортирован перед любыми AWS-зависимыми модулями.
"""

import os
import sys
import logging

# Настраиваем логирование
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

# Устанавливаем тестовое окружение
os.environ['ENVIRONMENT'] = 'test'
os.environ['AWS_REGION'] = 'eu-north-1'
os.environ['AWS_ACCESS_KEY_ID'] = 'test'
os.environ['AWS_SECRET_ACCESS_KEY'] = 'test'
os.environ['TABLE_PREFIX'] = 'Test-'

# Добавляем путь к проекту в sys.path
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

# Добавляем текущую директорию тестов
tests_dir = os.path.dirname(os.path.abspath(__file__))
if tests_dir not in sys.path:
    sys.path.insert(0, tests_dir)

# Функция для получения списка изображений в локальной директории
def list_local_images(directory):
    """
    Функция для получения списка изображений в директории.
    
    Args:
        directory (str): Путь к директории с изображениями
        
    Returns:
        list: Список путей к изображениям
    """
    image_extensions = ('.jpg', '.jpeg', '.png', '.gif', '.bmp')
    if not os.path.exists(directory):
        return []
        
    return [
        os.path.join(directory, f) for f in os.listdir(directory)
        if os.path.isfile(os.path.join(directory, f)) and 
        f.lower().endswith(image_extensions)
    ]
