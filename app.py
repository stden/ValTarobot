"""
Этот файл служит точкой входа для uvicorn.
Запустите приложение с помощью: uvicorn app:app --host 0.0.0.0 --port 5000 --reload
"""
import os
import logging

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel

# Используем существующие модели и базу данных
from models import BotText
from db import get_db_session, init_db
from bot_texts import get_all_texts, update_text

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Создаем приложение FastAPI
app = FastAPI(title="Tarot Bot Admin Panel")

# Создаем директорию templates, если она еще не существует
os.makedirs("templates", exist_ok=True)

# Настраиваем шаблоны Jinja2
templates = Jinja2Templates(directory="templates")

# Настраиваем статические файлы
app.mount("/static", StaticFiles(directory="static"), name="static")

# Инициализируем базу данных при старте
@app.on_event("startup")
async def startup_db_client():
    init_db()
    logger.info("База данных инициализирована")

# Модель для обновления текста бота
class BotTextUpdate(BaseModel):
    text: str

@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    """Главная страница приложения."""
    return templates.TemplateResponse("index.html", {"request": request})

@app.get("/api/bot-texts")
async def get_bot_texts():
    """API для получения всех текстов бота."""
    with get_db_session() as session:
        # Формируем список для JSON ответа
        result = [
            {"id": text.id, "key": text.key, "text": text.text, "description": text.description}
            for text in session.query(BotText).all()
        ]
        
        return result

@app.get("/api/bot-text/{text_id}")
async def get_bot_text(text_id: int):
    """API для получения конкретного текста бота по ID."""
    with get_db_session() as session:
        text = session.query(BotText).filter_by(id=text_id).first()
        if not text:
            return JSONResponse(
                status_code=404,
                content={"detail": "Текст не найден"}
            )
        return {
            "id": text.id, 
            "key": text.key, 
            "text": text.text,
            "description": text.description
        }

@app.get("/api/bot-text/key/{key}")
async def get_bot_text_by_key(key: str):
    """API для получения конкретного текста бота по ключу."""
    with get_db_session() as session:
        text = session.query(BotText).filter_by(key=key).first()
        if not text:
            return JSONResponse(
                status_code=404,
                content={"detail": f"Текст с ключом '{key}' не найден"}
            )
        return {
            "id": text.id, 
            "key": text.key, 
            "text": text.text,
            "description": text.description
        }

@app.put("/api/bot-text/{text_id}")
async def update_bot_text(text_id: int, text_update: BotTextUpdate):
    """API для обновления текста бота по ID."""
    with get_db_session() as session:
        text = session.query(BotText).filter_by(id=text_id).first()
        if not text:
            return JSONResponse(
                status_code=404,
                content={"detail": "Текст не найден"}
            )
        
        # Используем функцию из bot_texts.py для обновления текста
        success = update_text(session, text.key, text_update.text)
        
        if success:
            return {"success": True, "message": f"Текст для ключа '{text.key}' успешно обновлен"}
        else:
            return JSONResponse(
                status_code=500,
                content={"detail": "Ошибка при обновлении текста"}
            )

@app.put("/api/bot-text/key/{key}")
async def update_bot_text_by_key(key: str, text_update: BotTextUpdate):
    """API для обновления текста бота по ключу."""
    with get_db_session() as session:
        success = update_text(session, key, text_update.text)
        
        if success:
            return {"success": True, "message": f"Текст для ключа '{key}' успешно обновлен"}
        else:
            return JSONResponse(
                status_code=404,
                content={"detail": f"Текст с ключом '{key}' не найден или произошла ошибка при обновлении"}
            )

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app:app", host="0.0.0.0", port=5000, reload=True)