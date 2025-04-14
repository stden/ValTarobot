
"""
Модуль для создания WSGI приложения, которое подходит для gunicorn.
"""

from fastapi import FastAPI, Request, HTTPException, Depends
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel
import os
from db import get_db_session, init_db
from models import BotText

# Создаем FastAPI приложение для веб-интерфейса
app = FastAPI(title="Tarot Bot Admin Panel")
app.secret_key = os.environ.get("SECRET_KEY", "tarot_bot_default_secret")

# Настраиваем шаблоны Jinja2
templates = Jinja2Templates(directory="templates")

# Модель для обновления текста бота
class BotTextUpdate(BaseModel):
    text: str

# Инициализируем базу данных при старте приложения
@app.on_event("startup")
async def startup_db_client():
    init_db()

@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    """Главная страница приложения."""
    return templates.TemplateResponse("index.html", {"request": request})

@app.get("/api/bot-texts")
async def get_bot_texts():
    """API для получения всех текстов бота."""
    with get_db_session() as session:
        from bot_texts import get_all_texts
        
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
            raise HTTPException(status_code=404, detail="Текст не найден")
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
            raise HTTPException(status_code=404, detail=f"Текст с ключом '{key}' не найден")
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
            raise HTTPException(status_code=404, detail="Текст не найден")
        
        # Используем функцию из bot_texts.py для обновления текста
        from bot_texts import update_text
        success = update_text(session, text.key, text_update.text)
        
        if success:
            return {"success": True, "message": f"Текст для ключа '{text.key}' успешно обновлен"}
        else:
            raise HTTPException(status_code=500, detail="Ошибка при обновлении текста")

@app.put("/api/bot-text/key/{key}")
async def update_bot_text_by_key(key: str, text_update: BotTextUpdate):
    """API для обновления текста бота по ключу."""
    with get_db_session() as session:
        from bot_texts import update_text
        
        success = update_text(session, key, text_update.text)
        
        if success:
            return {"success": True, "message": f"Текст для ключа '{key}' успешно обновлен"}
        else:
            raise HTTPException(status_code=404, detail=f"Текст с ключом '{key}' не найден или произошла ошибка при обновлении")

if __name__ == '__main__':
    # Запуск приложения самостоятельно (для разработки)
    import uvicorn
    uvicorn.run("wsgi_app:app", host="0.0.0.0", port=5000, reload=True)
