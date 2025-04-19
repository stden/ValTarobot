"""
Setup для тестирования без AWS зависимостей.
Должен быть импортирован перед любыми AWS-зависимыми модулями.
"""

import os
import sys

# Устанавливаем тестовое окружение
os.environ['ENVIRONMENT'] = 'test'
os.environ['AWS_REGION'] = 'eu-north-1'
os.environ['AWS_ACCESS_KEY_ID'] = 'test'
os.environ['AWS_SECRET_ACCESS_KEY'] = 'test'
os.environ['TABLE_PREFIX'] = 'Test-'

# Импортируем mock AWS setup перед любыми другими импортами
import mock_aws_setup

# Импортируем legacy интерфейсы для совместимости
from db import Base, get_db_session, init_db
