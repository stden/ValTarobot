"""
Router for users API endpoints.
This module provides API endpoints for managing users.
"""
import logging
from typing import Optional, List, Dict

from fastapi import APIRouter, HTTPException, Depends, Query
from pydantic import BaseModel

from dynamo_models import UserModel, ReadingModel
from api_routers.auth import verify_api_key, verify_admin

# Setup logging
logger = logging.getLogger(__name__)

# Create router
router = APIRouter(prefix="/api", tags=["Users"])

# Endpoints
@router.get("/users", dependencies=[Depends(verify_admin)])
async def get_users(limit: int = Query(100, description="Максимальное количество пользователей")):
    """Получение списка пользователей."""
    try:
        users = []
        for user in UserModel.scan(limit=limit):
            users.append({
                "telegram_id": user.telegram_id,
                "username": user.username,
                "first_name": user.first_name,
                "last_name": user.last_name,
                "created_at": user.created_at.isoformat() if user.created_at else None,
                "last_reading_date": user.last_reading_date.isoformat() if user.last_reading_date else None
            })
        return users
    except Exception as e:
        logger.error(f"Ошибка при получении пользователей: {e}")
        raise HTTPException(status_code=500, detail=f"Ошибка при получении пользователей: {str(e)}")

@router.get("/user/{telegram_id}", dependencies=[Depends(verify_api_key)])
async def get_user(telegram_id: int):
    """Получение пользователя по Telegram ID."""
    try:
        user = UserModel.get(telegram_id)
        return {
            "telegram_id": user.telegram_id,
            "username": user.username,
            "first_name": user.first_name,
            "last_name": user.last_name,
            "created_at": user.created_at.isoformat() if user.created_at else None,
            "last_reading_date": user.last_reading_date.isoformat() if user.last_reading_date else None,
            "can_read_daily": user.can_read_daily
        }
    except UserModel.DoesNotExist:
        raise HTTPException(status_code=404, detail=f"Пользователь с Telegram ID {telegram_id} не найден")
    except Exception as e:
        logger.error(f"Ошибка при получении пользователя {telegram_id}: {e}")
        raise HTTPException(status_code=500, detail=f"Ошибка при получении пользователя: {str(e)}")

@router.get("/user/{telegram_id}/readings", dependencies=[Depends(verify_api_key)])
async def get_user_readings(
        telegram_id: int,
        limit: int = Query(10, description="Максимальное количество чтений")
):
    """Получение чтений пользователя."""
    try:
        readings = []
        user_readings = ReadingModel.scan(
            filter_condition=(ReadingModel.telegram_id == telegram_id),
            limit=limit
        )

        for reading in user_readings:
            readings.append({
                "id": reading.id,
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

        # Сортируем по времени, сначала новые
        readings.sort(key=lambda x: x["timestamp"] if x["timestamp"] else "", reverse=True)
        return readings
    except Exception as e:
        logger.error(f"Ошибка при получении чтений пользователя {telegram_id}: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Ошибка при получении чтений пользователя: {str(e)}"
        )