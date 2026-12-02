"""
Router for buttons API endpoints.
This module provides API endpoints for managing bot buttons.
"""
import logging
from typing import Optional, List, Dict

from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel

from dynamo_models import ButtonModel
from dynamo_buttons import get_all_buttons, update_button, create_button
from api_routers.auth import verify_api_key

# Setup logging
logger = logging.getLogger(__name__)

# Create router
router = APIRouter(prefix="/api", tags=["Buttons"])

# Models
class ButtonUpdate(BaseModel):
    text: str
    url: Optional[str] = None
    category: Optional[str] = None
    description: Optional[str] = None
    is_visible: Optional[bool] = None

class ButtonCreate(BaseModel):
    button_id: str
    text: str
    url: Optional[str] = None
    category: str = "default"
    description: Optional[str] = None
    is_visible: bool = True

# Endpoints
@router.get("/buttons")
async def get_buttons():
    """Получение всех кнопок бота."""
    try:
        buttons = get_all_buttons()
        return buttons
    except Exception as e:
        logger.error(f"Ошибка при получении кнопок: {e}")
        raise HTTPException(status_code=500, detail=f"Ошибка при получении кнопок: {str(e)}")

@router.get("/buttons/category/{category}")
async def get_buttons_by_category(category: str):
    """Получение кнопок бота по категории."""
    try:
        buttons = ButtonModel.get_buttons_by_category(category)
        return [
            {
                "button_id": button.button_id,
                "text": button.text,
                "url": button.url,
                "category": button.category,
                "description": button.description if hasattr(button, 'description') else None,
                "is_visible": button.is_visible
            }
            for button in buttons
        ]
    except Exception as e:
        logger.error(f"Ошибка при получении кнопок категории '{category}': {e}")
        raise HTTPException(status_code=500, detail=f"Ошибка при получении кнопок: {str(e)}")

@router.get("/button/{button_id}")
async def get_button(button_id: str):
    """Получение кнопки бота по ID."""
    try:
        button = ButtonModel.get(button_id)
        return {
            "button_id": button.button_id,
            "text": button.text,
            "url": button.url,
            "category": button.category,
            "description": button.description if hasattr(button, 'description') else None,
            "is_visible": button.is_visible
        }
    except ButtonModel.DoesNotExist:
        raise HTTPException(status_code=404, detail=f"Кнопка с ID '{button_id}' не найдена")
    except Exception as e:
        logger.error(f"Ошибка при получении кнопки '{button_id}': {e}")
        raise HTTPException(status_code=500, detail=f"Ошибка при получении кнопки: {str(e)}")

@router.post("/button", dependencies=[Depends(verify_api_key)])
async def create_button_api(button_data: ButtonCreate):
    """Создание новой кнопки бота."""
    try:
        # Проверяем, существует ли кнопка с таким ID
        try:
            existing_button = ButtonModel.get(button_data.button_id)
            if existing_button:
                raise HTTPException(
                    status_code=409,
                    detail=f"Кнопка с ID '{button_data.button_id}' уже существует"
                )
        except ButtonModel.DoesNotExist:
            pass

        # Создаем новую кнопку
        success = create_button(
            button_id=button_data.button_id,
            text=button_data.text,
            url=button_data.url,
            category=button_data.category,
            description=button_data.description,
            is_visible=button_data.is_visible
        )

        if not success:
            raise HTTPException(status_code=500, detail="Ошибка при создании кнопки")

        return {"success": True, "message": f"Кнопка '{button_data.button_id}' успешно создана"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Ошибка при создании кнопки: {e}")
        raise HTTPException(status_code=500, detail=f"Ошибка при создании кнопки: {str(e)}")

@router.put("/button/{button_id}", dependencies=[Depends(verify_api_key)])
async def update_button_api(button_id: str, button_data: ButtonUpdate):
    """Обновление кнопки бота."""
    try:
        # Проверяем существование кнопки
        try:
            existing_button = ButtonModel.get(button_id)
        except ButtonModel.DoesNotExist:
            raise HTTPException(status_code=404, detail=f"Кнопка с ID '{button_id}' не найдена")

        # Собираем словарь обновлений (только непустые поля)
        updates = {"text": button_data.text}
        if button_data.url is not None:
            updates["url"] = button_data.url
        if button_data.category is not None:
            updates["category"] = button_data.category
        if button_data.description is not None:
            updates["description"] = button_data.description
        if button_data.is_visible is not None:
            updates["is_visible"] = button_data.is_visible

        # Выполняем обновление
        success = update_button(button_id, **updates)

        if success:
            return {"success": True, "message": f"Кнопка '{button_id}' успешно обновлена"}
        else:
            raise HTTPException(status_code=500, detail="Ошибка при обновлении кнопки")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Ошибка при обновлении кнопки '{button_id}': {e}")
        raise HTTPException(status_code=500, detail=f"Ошибка при обновлении кнопки: {str(e)}")

@router.delete("/button/{button_id}", dependencies=[Depends(verify_api_key)])
async def delete_button(button_id: str):
    """Удаление кнопки бота."""
    try:
        # Проверяем существование кнопки
        try:
            button = ButtonModel.get(button_id)
        except ButtonModel.DoesNotExist:
            raise HTTPException(status_code=404, detail=f"Кнопка с ID '{button_id}' не найдена")

        # Удаляем кнопку
        button.delete()

        return {"success": True, "message": f"Кнопка '{button_id}' успешно удалена"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Ошибка при удалении кнопки '{button_id}': {e}")
        raise HTTPException(status_code=500, detail=f"Ошибка при удалении кнопки: {str(e)}")
