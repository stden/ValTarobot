"""
Router for readings API endpoints.
This module provides API endpoints for managing Tarot readings.
"""
import logging
from typing import Optional, List, Dict

from fastapi import APIRouter, HTTPException, Depends, Query
from pydantic import BaseModel

from dynamo_models import ReadingModel, UserModel
from dynamo_tarot_data import get_daily_card, get_random_card
from api_routers.auth import verify_api_key, verify_admin

# Setup logging
logger = logging.getLogger(__name__)

# Create router
router = APIRouter(prefix="/api", tags=["Readings"])

# Models
class ReadingRequest(BaseModel):
    telegram_id: int
    question: Optional[str] = None
    layout_type: str = "single"

# Endpoints
@router.get("/readings", dependencies=[Depends(verify_admin)])
async def get_readings(limit: int = Query(100, description="Максимальное количество чтений")):
    """Получение всех чтений."""
    try:
        readings = []
        for reading in ReadingModel.scan(limit=limit):
            readings.append({
                "id": reading.id,
                "telegram_id": reading.telegram_id,
                "layout_type": reading.layout_type,
                "timestamp": reading.timestamp.isoformat() if reading.timestamp else None,
                "question": reading.question,
                "cards": [
                    {
                        "card_id": card_map.card_id,
                        "name": card_map.name,
                        "position": card_map.position,
                        "is_reversed": card_map.is_reversed
                    } for card_map in reading.cards
                ],
                "interpretation": reading.interpretation
            })
        return readings
    except Exception as e:
        logger.error(f"Ошибка при получении чтений: {e}")
        raise HTTPException(status_code=500, detail=f"Ошибка при получении чтений: {str(e)}")

@router.get("/reading/{reading_id}", dependencies=[Depends(verify_api_key)])
async def get_reading(reading_id: str):
    """Получение чтения по ID."""
    try:
        reading = ReadingModel.get(reading_id)
        return {
            "id": reading.id,
            "telegram_id": reading.telegram_id,
            "layout_type": reading.layout_type,
            "timestamp": reading.timestamp.isoformat() if reading.timestamp else None,
            "question": reading.question,
            "cards": [
                {
                    "card_id": card_map.card_id,
                    "name": card_map.name,
                    "position": card_map.position,
                    "is_reversed": card_map.is_reversed
                } for card_map in reading.cards
            ],
            "interpretation": reading.interpretation
        }
    except ReadingModel.DoesNotExist:
        raise HTTPException(status_code=404, detail=f"Чтение с ID {reading_id} не найдено")
    except Exception as e:
        logger.error(f"Ошибка при получении чтения {reading_id}: {e}")
        raise HTTPException(status_code=500, detail=f"Ошибка при получении чтения: {str(e)}")

@router.post("/reading", dependencies=[Depends(verify_api_key)])
async def create_reading(request: ReadingRequest):
    """Создание нового чтения."""
    try:
        # Получаем пользователя
        try:
            user = UserModel.get(request.telegram_id)
        except UserModel.DoesNotExist:
            # Создаем пользователя, если он не существует
            user = UserModel(telegram_id=request.telegram_id)
            user.save()

        # Получаем случайную карту
        card, is_reversed = get_random_card()

        # Создаем запись о чтении
        cards_data = [{
            'card_id': card['id'],
            'name': card['name'],
            'position': 'single',
            'is_reversed': is_reversed
        }]

        meaning = card['reversed_meaning'] if is_reversed else card['upright_meaning']
        interpretation = f"Карта: {card['name']}\n\n{meaning}"

        reading = ReadingModel.create_reading(
            telegram_id=request.telegram_id,
            layout_type=request.layout_type,
            cards=cards_data,
            question=request.question,
            interpretation=interpretation
        )

        if reading is None:
            raise HTTPException(status_code=500, detail="Ошибка при создании чтения")

        return {
            "success": True,
            "reading_id": reading.id,
            "card": card,
            "is_reversed": is_reversed,
            "interpretation": interpretation
        }
    except Exception as e:
        logger.error(f"Ошибка при создании чтения: {e}")
        raise HTTPException(status_code=500, detail=f"Ошибка при создании чтения: {str(e)}")

@router.post("/user/{telegram_id}/daily-card", dependencies=[Depends(verify_api_key)])
async def request_daily_card(telegram_id: int):
    """Запрос ежедневной карты для пользователя."""
    daily_card = get_daily_card(telegram_id)

    if daily_card is None:
        raise HTTPException(
            status_code=403,
            detail="Пользователь уже получал карту сегодня или произошла ошибка"
        )

    return daily_card