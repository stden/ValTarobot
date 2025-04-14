"""
Этот файл служит точкой входа для gunicorn с использованием FastAPI.
"""
import os
from asgiref.wsgi import WsgiToAsgi
from main_web import app

# Оборачиваем ASGI приложение в WSGI
asgi_app = app
wsgi_app = WsgiToAsgi(asgi_app)

# Для использования с gunicorn
application = wsgi_app

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=port)