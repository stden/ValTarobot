"""
Этот файл реализует веб-интерфейс для управления текстами бота с использованием Flask.
"""
import os
import logging
import requests
from flask import Flask, jsonify, redirect, request, render_template

# Настройка логирования
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Создаем Flask приложение
app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "default_secret_key")

# URL FastAPI сервера, который запущен в workflow telegramBot
FASTAPI_URL = "http://localhost:5000"

@app.route('/')
def index():
    """Главная страница приложения."""
    # Перенаправляем на FastAPI сервер
    return redirect(FASTAPI_URL, code=302)

@app.route('/api/bot-texts', methods=['GET'])
def get_bot_texts_api():
    """API для получения всех текстов бота."""
    try:
        response = requests.get(f"{FASTAPI_URL}/api/bot-texts")
        return jsonify(response.json())
    except Exception as e:
        logger.error(f"Ошибка при получении текстов бота: {e}")
        return jsonify({"error": "Не удалось получить тексты бота"}), 500

@app.route('/api/bot-texts/<int:text_id>', methods=['GET'])
def get_bot_text_api(text_id):
    """API для получения конкретного текста бота по ID."""
    try:
        response = requests.get(f"{FASTAPI_URL}/api/bot-texts/{text_id}")
        return jsonify(response.json())
    except Exception as e:
        logger.error(f"Ошибка при получении текста бота: {e}")
        return jsonify({"error": "Не удалось получить текст бота"}), 500

@app.route('/api/bot-texts/key/<key>', methods=['GET'])
def get_bot_text_by_key_api(key):
    """API для получения конкретного текста бота по ключу."""
    try:
        response = requests.get(f"{FASTAPI_URL}/api/bot-texts/key/{key}")
        return jsonify(response.json())
    except Exception as e:
        logger.error(f"Ошибка при получении текста бота по ключу: {e}")
        return jsonify({"error": "Не удалось получить текст бота"}), 500

@app.route('/api/bot-texts/<int:text_id>', methods=['PUT'])
def update_bot_text_api(text_id):
    """API для обновления текста бота по ID."""
    try:
        data = request.json
        response = requests.put(
            f"{FASTAPI_URL}/api/bot-texts/{text_id}",
            json=data
        )
        return jsonify(response.json())
    except Exception as e:
        logger.error(f"Ошибка при обновлении текста бота: {e}")
        return jsonify({"error": "Не удалось обновить текст бота"}), 500

@app.route('/api/bot-texts/key/<key>', methods=['PUT'])
def update_bot_text_by_key_api(key):
    """API для обновления текста бота по ключу."""
    try:
        data = request.json
        response = requests.put(
            f"{FASTAPI_URL}/api/bot-texts/key/{key}",
            json=data
        )
        return jsonify(response.json())
    except Exception as e:
        logger.error(f"Ошибка при обновлении текста бота по ключу: {e}")
        return jsonify({"error": "Не удалось обновить текст бота"}), 500

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000, debug=True)