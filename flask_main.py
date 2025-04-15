import logging
from flask import Flask, jsonify, redirect
import os

# Настройка логирования
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Создаем Flask приложение
app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "default_secret_key")

@app.route('/')
def index():
    """
    Перенаправляет запрос на Uvicorn сервер.
    """
    return redirect('http://localhost:5000/', code=302)

@app.route('/health')
def health():
    """
    Проверка здоровья для Flask приложения.
    """
    return jsonify({"status": "ok"})

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)