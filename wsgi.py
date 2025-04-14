"""
Этот файл служит точкой входа для gunicorn с использованием FastAPI.
"""
import logging
from main_web import app
from asgiref.wsgi import WsgiToAsgi

# Настройка логирования
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Адаптер WSGI к ASGI для совместимости с обычным Gunicorn
asgi_app = WsgiToAsgi(app)

# Для совместимости с Gunicorn без специального worker-класса
application = asgi_app