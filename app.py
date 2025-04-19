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

# Используем DynamoDB модели и функции
from dynamo_models import BotTextModel, init_dynamodb
from dynamo_bot_texts import get_all_texts, update_text, get_text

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
    init_dynamodb()
    logger.info("База данных DynamoDB инициализирована")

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
    try:
        # Получаем все тексты из DynamoDB
        texts_dict = get_all_texts()

        # Формируем список для JSON ответа
        result = []
        for key, text in texts_dict.items():
            try:
                # Получаем полную информацию о тексте
                text_obj = BotTextModel.get(key)
                result.append({
                    "id": key,  # В DynamoDB используем key как id
                    "key": key,
                    "text": text,
                    "description": text_obj.description if hasattr(text_obj, 'description') else None
                })
            except Exception as e:
                logger.error(f"Ошибка при получении текста {key}: {e}")
                result.append({
                    "id": key,
                    "key": key,
                    "text": text,
                    "description": None
                })

        return result
    except Exception as e:
        logger.error(f"Ошибка при получении всех текстов: {e}")
        return []

@app.get("/api/bot-text/{text_id}")
async def get_bot_text(text_id: str):
    """API для получения конкретного текста бота по ID."""
    try:
        # В DynamoDB id и key - это одно и то же
        text_obj = BotTextModel.get(text_id)
        return {
            "id": text_id,
            "key": text_id,
            "text": text_obj.text,
            "description": text_obj.description if hasattr(text_obj, 'description') else None
        }
    except BotTextModel.DoesNotExist:
        return JSONResponse(
            status_code=404,
            content={"detail": "Текст не найден"}
        )
    except Exception as e:
        logger.error(f"Ошибка при получении текста {text_id}: {e}")
        return JSONResponse(
            status_code=500,
            content={"detail": f"Ошибка при получении текста: {str(e)}"}
        )

@app.get("/api/bot-text/key/{key}")
async def get_bot_text_by_key(key: str):
    """API для получения конкретного текста бота по ключу."""
    try:
        # Получаем текст по ключу
        text_obj = BotTextModel.get(key)
        return {
            "id": key,  # В DynamoDB id и key - это одно и то же
            "key": key,
            "text": text_obj.text,
            "description": text_obj.description if hasattr(text_obj, 'description') else None
        }
    except BotTextModel.DoesNotExist:
        return JSONResponse(
            status_code=404,
            content={"detail": f"Текст с ключом '{key}' не найден"}
        )
    except Exception as e:
        logger.error(f"Ошибка при получении текста по ключу {key}: {e}")
        return JSONResponse(
            status_code=500,
            content={"detail": f"Ошибка при получении текста: {str(e)}"}
        )

@app.put("/api/bot-text/{text_id}")
async def update_bot_text(text_id: str, text_update: BotTextUpdate):
    """API для обновления текста бота по ID."""
    try:
        # Проверяем, существует ли текст
        text_obj = BotTextModel.get(text_id)

        # Используем функцию из dynamo_bot_texts.py для обновления текста
        success = update_text(text_id, text_update.text)

        if success:
            return {"success": True, "message": f"Текст для ключа '{text_id}' успешно обновлен"}
        else:
            return JSONResponse(
                status_code=500,
                content={"detail": "Ошибка при обновлении текста"}
            )
    except BotTextModel.DoesNotExist:
        return JSONResponse(
            status_code=404,
            content={"detail": "Текст не найден"}
        )
    except Exception as e:
        logger.error(f"Ошибка при обновлении текста {text_id}: {e}")
        return JSONResponse(
            status_code=500,
            content={"detail": f"Ошибка при обновлении текста: {str(e)}"}
        )

@app.put("/api/bot-text/key/{key}")
async def update_bot_text_by_key(key: str, text_update: BotTextUpdate):
    """API для обновления текста бота по ключу."""
    try:
        # Используем функцию из dynamo_bot_texts.py для обновления текста
        success = update_text(key, text_update.text)

        if success:
            return {"success": True, "message": f"Текст для ключа '{key}' успешно обновлен"}
        else:
            return JSONResponse(
                status_code=404,
                content={"detail": f"Текст с ключом '{key}' не найден или произошла ошибка при обновлении"}
            )
    except Exception as e:
        logger.error(f"Ошибка при обновлении текста по ключу {key}: {e}")
        return JSONResponse(
            status_code=500,
            content={"detail": f"Ошибка при обновлении текста: {str(e)}"}
        )

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app:app", host="0.0.0.0", port=5000, reload=True)
