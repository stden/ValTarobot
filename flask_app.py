"""
Этот файл реализует веб-интерфейс для управления текстами бота с использованием Flask.
"""
import logging
import os
from flask import Flask, render_template, jsonify, request, abort
from sqlalchemy import create_engine, Column, Integer, String, Text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, scoped_session

from models import BotText
from db import init_db, get_db_session
from bot_texts import get_all_texts, update_text

# Настраиваем логирование
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", 
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Создаем Flask приложение
app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "secret-key-for-tarot-bot")

# Инициализируем базу данных
init_db()

@app.route('/')
def index():
    """Главная страница приложения."""
    return render_template('index.html')

@app.route('/api/bot-texts', methods=['GET'])
def get_bot_texts_api():
    """API для получения всех текстов бота."""
    try:
        with get_db_session() as session:
            texts = get_all_texts(session)
            return jsonify(texts)
    except Exception as e:
        logger.error(f"Ошибка при получении текстов бота: {e}")
        return jsonify({"error": str(e)}), 500

@app.route('/api/bot-texts/<int:text_id>', methods=['GET'])
def get_bot_text_api(text_id):
    """API для получения конкретного текста бота по ID."""
    try:
        with get_db_session() as session:
            text = session.query(BotText).filter(BotText.id == text_id).first()
            if not text:
                return jsonify({"error": "Текст не найден"}), 404
            return jsonify({
                "id": text.id,
                "key": text.key,
                "text": text.text,
                "description": text.description
            })
    except Exception as e:
        logger.error(f"Ошибка при получении текста бота: {e}")
        return jsonify({"error": str(e)}), 500

@app.route('/api/bot-texts/key/<string:key>', methods=['GET'])
def get_bot_text_by_key_api(key):
    """API для получения конкретного текста бота по ключу."""
    try:
        with get_db_session() as session:
            text = session.query(BotText).filter(BotText.key == key).first()
            if not text:
                return jsonify({"error": "Текст не найден"}), 404
            return jsonify({
                "id": text.id,
                "key": text.key,
                "text": text.text,
                "description": text.description
            })
    except Exception as e:
        logger.error(f"Ошибка при получении текста бота: {e}")
        return jsonify({"error": str(e)}), 500

@app.route('/api/bot-texts/<int:text_id>', methods=['PUT'])
def update_bot_text_api(text_id):
    """API для обновления текста бота по ID."""
    try:
        data = request.get_json()
        if not data or not isinstance(data, dict) or "text" not in data:
            return jsonify({"error": "Неверный формат данных"}), 400
        
        with get_db_session() as session:
            text = session.query(BotText).filter(BotText.id == text_id).first()
            if not text:
                return jsonify({"error": "Текст не найден"}), 404
            
            success = update_text(session, text.key, data["text"])
            if success:
                return jsonify({"success": True, "message": "Текст обновлен"})
            else:
                return jsonify({"error": "Не удалось обновить текст"}), 500
    except Exception as e:
        logger.error(f"Ошибка при обновлении текста бота: {e}")
        return jsonify({"error": str(e)}), 500

@app.route('/api/bot-texts/key/<string:key>', methods=['PUT'])
def update_bot_text_by_key_api(key):
    """API для обновления текста бота по ключу."""
    try:
        data = request.get_json()
        if not data or not isinstance(data, dict) or "text" not in data:
            return jsonify({"error": "Неверный формат данных"}), 400
        
        with get_db_session() as session:
            text = session.query(BotText).filter(BotText.key == key).first()
            if not text:
                return jsonify({"error": "Текст не найден"}), 404
            
            success = update_text(session, key, data["text"])
            if success:
                return jsonify({"success": True, "message": "Текст обновлен"})
            else:
                return jsonify({"error": "Не удалось обновить текст"}), 500
    except Exception as e:
        logger.error(f"Ошибка при обновлении текста бота: {e}")
        return jsonify({"error": str(e)}), 500

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)