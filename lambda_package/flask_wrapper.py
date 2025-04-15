"""
Этот файл содержит Flask приложение, которое служит в качестве обертки для FastAPI.
Оно перенаправляет запросы к FastAPI приложению через обратный прокси.
"""
import logging
import os
from flask import Flask, request, Response
import requests

# Настраиваем логирование
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", 
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Создаем Flask приложение
app = Flask(__name__)

# URL FastAPI приложения (обычно будет запущено на другом порту)
FASTAPI_URL = os.environ.get("FASTAPI_URL", "http://localhost:8000")

@app.route('/', defaults={'path': ''})
@app.route('/<path:path>')
def proxy(path):
    """
    Проксирует все запросы к FastAPI приложению.
    """
    url = f"{FASTAPI_URL}/{path}"
    
    # Копируем все заголовки запроса
    headers = {key: value for (key, value) in request.headers if key != 'Host'}
    
    # Перенаправляем запрос на FastAPI
    resp = requests.request(
        method=request.method,
        url=url,
        headers=headers,
        data=request.get_data(),
        cookies=request.cookies,
        allow_redirects=False,
        params=request.args
    )
    
    # Создаем ответ
    response = Response(resp.content, resp.status_code)
    
    # Копируем заголовки ответа
    for key, value in resp.headers.items():
        if key.lower() != 'content-length':
            response.headers[key] = value
    
    return response

# Запускаем FastAPI в отдельном потоке при запуске
if __name__ == "__main__":
    # Запускаем FastAPI в отдельном процессе
    import subprocess
    import threading
    
    def run_fastapi():
        logger.info("Запуск FastAPI приложения на порту 8000...")
        subprocess.run(["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000"])
    
    # Запускаем FastAPI в отдельном потоке
    fastapi_thread = threading.Thread(target=run_fastapi)
    fastapi_thread.daemon = True
    fastapi_thread.start()
    
    # Запускаем Flask приложение
    app.run(host="0.0.0.0", port=5000, debug=True)