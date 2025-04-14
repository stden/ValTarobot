import os
from fastapi import FastAPI, Request, HTTPException, Depends
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import Session
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Используем существующие модели и базу данных
from models import BotText, Base
from db import get_db_session

# Создаем приложение FastAPI
app = FastAPI(title="Tarot Bot Admin Panel")

# Создаем директорию templates, если она еще не существует
os.makedirs("templates", exist_ok=True)

# Настраиваем шаблоны Jinja2
templates = Jinja2Templates(directory="templates")

# Модель для обновления текста бота
class BotTextUpdate(BaseModel):
    text: str

@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    """Главная страница приложения."""
    return templates.TemplateResponse("index.html", {"request": request})

@app.get("/api/bot-texts")
async def get_bot_texts():
    """API для получения текстов бота."""
    with get_db_session() as session:
        texts = session.query(BotText).all()
        result = [{"id": text.id, "key": text.key, "text": text.text} for text in texts]
        return result

@app.get("/api/bot-text/{text_id}")
async def get_bot_text(text_id: int):
    """API для получения конкретного текста бота."""
    with get_db_session() as session:
        text = session.query(BotText).filter(BotText.id == text_id).first()
        if not text:
            raise HTTPException(status_code=404, detail="Текст не найден")
        return {"id": text.id, "key": text.key, "text": text.text}

@app.put("/api/bot-text/{text_id}")
async def update_bot_text(text_id: int, text_update: BotTextUpdate):
    """API для обновления текста бота."""
    with get_db_session() as session:
        text = session.query(BotText).filter(BotText.id == text_id).first()
        if not text:
            raise HTTPException(status_code=404, detail="Текст не найден")
        
        text.text = text_update.text
        session.commit()
        
        return {"success": True, "message": "Текст успешно обновлен"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main_web:app", host="0.0.0.0", port=5000, reload=True)