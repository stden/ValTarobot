"""
Модуль для совместимости со старыми скриптами.
Экспортирует Flask-app для использования с gunicorn в workflows.
"""
import os
import sys
import logging
from flask import Flask, request, Response
import requests

# Настройка логирования
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", 
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Создаем Flask приложение для совместимости
app = Flask(__name__)

# FastAPI работает на порту 8000 через telegramBot workflow
FASTAPI_PORT = os.environ.get("FASTAPI_PORT", "8000")
FASTAPI_URL = f"http://localhost:{FASTAPI_PORT}"

@app.route('/', defaults={'path': ''})
@app.route('/<path:path>', methods=['GET', 'POST', 'PUT', 'DELETE', 'PATCH'])
def proxy(path):
    """
    Проксирует все запросы к FastAPI приложению.
    """
    url = f"{FASTAPI_URL}/{path}"
    
    # Получаем исходные заголовки
    headers = {key: value for (key, value) in request.headers if key != 'Host'}
    
    # Проксируем запрос
    try:
        resp = requests.request(
            method=request.method,
            url=url,
            headers=headers,
            params=request.args,
            data=request.get_data(),
            cookies=request.cookies,
            allow_redirects=False
        )
        
        # Создаем ответ
        response = Response(resp.content, resp.status_code)
        
        # Копируем заголовки
        for key, value in resp.headers.items():
            if key.lower() != 'transfer-encoding':
                response.headers[key] = value
                
        return response
    except requests.exceptions.RequestException as e:
        logger.error(f"Ошибка при проксировании запроса: {e}")
        return Response(f"Ошибка: {e}", status=500)

if __name__ == "__main__":
    # Запускаем Flask на порту 5000
    app.run(host="0.0.0.0", port=5000, debug=True)