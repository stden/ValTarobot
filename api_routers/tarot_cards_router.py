"""
Router for Tarot cards API endpoints.
This module provides API endpoints for managing Tarot cards.
"""
import logging
from typing import Optional, Dict, Any

from fastapi import APIRouter, HTTPException, Depends, File, UploadFile, Form
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from io import BytesIO

from dynamo_models import CardModel
from dynamo_tarot_data import get_card_by_id, get_random_card
from api_routers.auth import verify_api_key
from s3_utils import upload_fileobj, ensure_bucket_exists, check_s3_connection
from config import USE_S3_FOR_IMAGES, S3_BUCKET_NAME
from logging_utils import log_tg

# Setup logging
logger = logging.getLogger(__name__)

# Create router
router = APIRouter(prefix="/api", tags=["Tarot Cards"])

# Models
class CardCreate(BaseModel):
    key: str
    name: str
    description: str
    upright_meaning: str
    reversed_meaning: str
    image_url: Optional[str] = None

# Endpoints
@router.get("/cards")
async def get_all_cards():
    """Получение всех карт Таро."""
    log_tg("Получение всех карт Таро")
    try:
        cards = []
        for card in CardModel.scan():
            cards.append({
                "key": card.key,
                "name": card.name,
                "description": card.description,
                "upright_meaning": card.upright_meaning,
                "reversed_meaning": card.reversed_meaning,
                "image_url": card.image_url
            })
        return cards
    except Exception as e:
        logger.error(f"Ошибка при получении карт: {e}")
        raise HTTPException(status_code=500, detail=f"Ошибка при получении карт: {str(e)}")

@router.get("/card/random")
async def get_random_tarot_card():
    """Получение случайной карты Таро."""
    card, is_reversed = get_random_card()
    return {"card": card, "is_reversed": is_reversed}

@router.get("/card/{card_key}")
async def get_card(card_key: str):
    """Получение карты Таро по ключу."""
    try:
        card = CardModel.get(card_key)
        return {
            "key": card.key,
            "name": card.name,
            "description": card.description,
            "upright_meaning": card.upright_meaning,
            "reversed_meaning": card.reversed_meaning,
            "image_url": card.image_url
        }
    except CardModel.DoesNotExist:
        raise HTTPException(status_code=404, detail=f"Карта с ключом {card_key} не найдена")
    except Exception as e:
        logger.error(f"Ошибка при получении карты {card_key}: {e}")
        raise HTTPException(status_code=500, detail=f"Ошибка при получении карты: {str(e)}")

@router.post("/card", dependencies=[Depends(verify_api_key)])
async def create_card(card_data: CardCreate):
    """Создание новой карты Таро."""
    try:
        # Проверяем, существует ли карта с таким ключом
        try:
            existing_card = CardModel.get(card_data.key)
            if existing_card:
                raise HTTPException(
                    status_code=409,
                    detail=f"Карта с ключом {card_data.key} уже существует"
                )
        except CardModel.DoesNotExist:
            pass

        # Создаем новую карту
        card = CardModel(
            key=card_data.key,
            name=card_data.name,
            description=card_data.description,
            upright_meaning=card_data.upright_meaning,
            reversed_meaning=card_data.reversed_meaning,
            image_url=card_data.image_url
        )
        card.save()

        return {
            "success": True,
            "message": f"Карта '{card_data.name}' успешно создана",
            "card_key": card_data.key
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Ошибка при создании карты: {e}")
        raise HTTPException(status_code=500, detail=f"Ошибка при создании карты: {str(e)}")

@router.put("/card/{card_key}", dependencies=[Depends(verify_api_key)])
async def update_card(card_key: str, card_data: CardCreate):
    """Обновление карты Таро."""
    try:
        # Проверяем существование карты
        try:
            card = CardModel.get(card_key)
        except CardModel.DoesNotExist:
            raise HTTPException(status_code=404, detail=f"Карта с ключом {card_key} не найдена")

        # Обновляем поля карты
        card.name = card_data.name
        card.description = card_data.description
        card.upright_meaning = card_data.upright_meaning
        card.reversed_meaning = card_data.reversed_meaning
        card.image_url = card_data.image_url
        card.save()

        return {"success": True, "message": f"Карта с ключом {card_key} успешно обновлена"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Ошибка при обновлении карты {card_key}: {e}")
        raise HTTPException(status_code=500, detail=f"Ошибка при обновлении карты: {str(e)}")

@router.delete("/card/{card_key}", dependencies=[Depends(verify_api_key)])
async def delete_card(card_key: str):
    """Удаление карты Таро."""
    try:
        # Проверяем существование карты
        try:
            card = CardModel.get(card_key)
        except CardModel.DoesNotExist:
            raise HTTPException(status_code=404, detail=f"Карта с ключом {card_key} не найдена")

        # Удаляем карту
        card.delete()

        return {"success": True, "message": f"Карта с ключом {card_key} успешно удалена"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Ошибка при удалении карты {card_key}: {e}")
        raise HTTPException(status_code=500, detail=f"Ошибка при удалении карты: {str(e)}")

@router.post("/upload-card-image", dependencies=[Depends(verify_api_key)])
async def upload_card_image(file: UploadFile = File(...), card_key: Optional[str] = Form(None)):
    """
    Загрузка изображения карты в S3.

    Args:
        file: Файл изображения
        card_key: Ключ карты (опционально)

    Returns:
        dict: URL загруженного изображения
    """
    # Проверяем, включено ли использование S3
    if not USE_S3_FOR_IMAGES:
        raise HTTPException(
            status_code=400,
            detail="Загрузка изображений в S3 отключена. Установите USE_S3_FOR_IMAGES=True в конфигурации."
        )

    # Проверяем подключение к S3
    if not check_s3_connection():
        raise HTTPException(
            status_code=500,
            detail="Не удалось подключиться к S3. Проверьте учетные данные AWS и конфигурацию."
        )

    # Убеждаемся, что бакет существует
    if not ensure_bucket_exists():
        raise HTTPException(
            status_code=500,
            detail=f"Не удалось обеспечить существование бакета S3 {S3_BUCKET_NAME}."
        )

    try:
        # Проверяем, что файл является изображением
        content_type = file.content_type
        if not content_type or not content_type.startswith('image/'):
            raise HTTPException(
                status_code=400,
                detail=f"Файл должен быть изображением, получен {content_type}"
            )

        # Получаем расширение файла
        filename = file.filename
        extension = filename.split('.')[-1] if '.' in filename else 'jpg'

        # Создаем уникальное имя файла
        import uuid
        object_name = f"images/card_{card_key or uuid.uuid4()}.{extension}"

        # Читаем содержимое файла
        contents = await file.read()
        file_obj = BytesIO(contents)

        # Загружаем файл в S3
        s3_url = upload_fileobj(file_obj, object_name)

        if not s3_url:
            raise HTTPException(
                status_code=500,
                detail="Не удалось загрузить изображение в S3"
            )

        # Если указан ключ карты, обновляем URL изображения в базе данных
        if card_key:
            try:
                card = CardModel.get(card_key)
                card.image_url = s3_url
                card.save()
                logger.info(f"Обновлен URL изображения для карты {card_key}: {s3_url}")
            except CardModel.DoesNotExist:
                logger.warning(f"Карта с ключом {card_key} не найдена при обновлении URL изображения")
            except Exception as e:
                logger.error(f"Ошибка при обновлении URL изображения для карты {card_key}: {e}")

        return {"success": True, "image_url": s3_url, "card_key": card_key}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Ошибка при загрузке изображения: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Ошибка при загрузке изображения: {str(e)}"
        )
