"""
Тексты бота
"""
import logging
from typing import Optional

from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel

from api_routers.auth import verify_api_key
from dynamo_models import BotTextModel
from logging_utils import log_tg

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api", tags=["Bot Texts"])

class BotTextUpdate(BaseModel):
    text: str

class BotTextCreate(BaseModel):
    key: str
    text: str
    description: Optional[str] = None

# Endpoints
@router.get("/bot-texts")
async def get_bot_texts():
    """Получение всех текстов бота."""
    try:
        # Получаем все тексты из DynamoDB
        texts_dict = BotTextModel.get_all_texts()
        # Преобразуем в список для API
        r = []
        for key, text in texts_dict.items():
            # Получаем полную модель для описания
            try:
                bot_text = BotTextModel.get(key)
                description = bot_text.description
                r.append({"key": key, "text": text, "description": description})
            except BotTextModel.DoesNotExist:
                # Если запись не существует, добавляем только ключ и текст
                r.append({"key": key, "text": text, "description": None})
        return r
    except Exception as e:
        log_tg(f"Ошибка при получении всех текстов: {e}")
        return []

@router.get("/bot-text/key/{key}")
async def get_bot_text_by_key(key: str):
    """ Получение текста бота по ключу """
    try:
        bot_text = BotTextModel.get(key)
        return {
            "key": bot_text.key,
            "text": bot_text.text,
            "description": bot_text.description if hasattr(bot_text, 'description') else None
        }
    except BotTextModel.DoesNotExist:
        raise HTTPException(status_code=404, detail=f"Текст с ключом '{key}' не найден")

@router.post("/bot-text", dependencies=[Depends(verify_api_key)])
async def create_bot_text(text_data: BotTextCreate):
    """ Создание нового текста бота """
    try:
        # Проверяем, существует ли уже текст с таким ключом
        try:
            existing_text = BotTextModel.get(text_data.key)
            if existing_text:
                raise HTTPException(
                    status_code=409,
                    detail=f"Текст с ключом '{text_data.key}' уже существует"
                )
        except BotTextModel.DoesNotExist:
            pass

        # Создаем новый текст
        result = BotTextModel.create_text(
            key=text_data.key,
            text=text_data.text,
            description=text_data.description
        )

        if result is None:
            raise HTTPException(status_code=500, detail="Ошибка при создании текста")

        return {"success": True, "message": f"Текст '{text_data.key}' успешно создан"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Ошибка при создании текста: {e}")
        raise HTTPException(status_code=500, detail=f"Ошибка при создании текста: {str(e)}")

@router.put("/bot-text/key/{key}", dependencies=[Depends(verify_api_key)])
async def update_bot_text_by_key(key: str, text_update: BotTextUpdate):
    """Обновление текста бота по ключу."""
    try:
        success = BotTextModel.update_text(key, text_update.text)
        if success:
            return {"success": True, "message": f"Текст для ключа '{key}' успешно обновлен"}
        else:
            raise HTTPException(
                status_code=404,
                detail=f"Текст с ключом '{key}' не найден или произошла ошибка при обновлении"
            )
    except Exception as e:
        logger.error(f"Ошибка при обновлении текста '{key}': {e}")
        raise HTTPException(status_code=500, detail=f"Ошибка при обновлении текста: {str(e)}")
