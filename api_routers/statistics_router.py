"""
Router for statistics API endpoints.
This module provides API endpoints for retrieving system statistics.
"""
import logging
from typing import Optional, Dict, Any
from datetime import datetime, timedelta

from fastapi import APIRouter, HTTPException, Depends

from dynamo_models import UserModel, ReadingModel, CardModel, OpenAIPromptModel, BotTextModel
from api_routers.auth import verify_admin

# Setup logging
logger = logging.getLogger(__name__)

# Create router
router = APIRouter(prefix="/api", tags=["Statistics"])

# Endpoints
@router.get("/statistics", dependencies=[Depends(verify_admin)])
async def get_statistics():
    """Получение общей статистики."""
    try:
        # Количество пользователей
        users_count = UserModel.count()

        # Количество чтений
        readings_count = 0
        for _ in ReadingModel.scan():
            readings_count += 1

        # Количество текстов
        texts_count = 0
        for _ in BotTextModel.scan():
            texts_count += 1

        # Количество промптов
        prompts_count = 0
        for _ in OpenAIPromptModel.scan():
            prompts_count += 1

        # Количество карт
        cards_count = 0
        for _ in CardModel.scan():
            cards_count += 1

        # Статистика по типам раскладов
        layout_stats = {}
        for reading in ReadingModel.scan():
            layout_type = reading.layout_type
            layout_stats[layout_type] = layout_stats.get(layout_type, 0) + 1

        # Последние 30 дней
        today = datetime.now()
        thirty_days_ago = today - timedelta(days=30)

        # Чтения за последние 30 дней
        recent_readings = 0
        for reading in ReadingModel.scan():
            if reading.timestamp and reading.timestamp >= thirty_days_ago:
                recent_readings += 1

        # Новые пользователи за последние 30 дней
        new_users = 0
        for user in UserModel.scan():
            if user.created_at and user.created_at >= thirty_days_ago:
                new_users += 1

        return {
            "total_users": users_count,
            "total_readings": readings_count,
            "total_texts": texts_count,
            "total_prompts": prompts_count,
            "total_cards": cards_count,
            "layout_statistics": layout_stats,
            "recent_readings": recent_readings,
            "new_users_last_30_days": new_users,
            "generated_at": datetime.now().isoformat()
        }
    except Exception as e:
        logger.error(f"Ошибка при получении статистики: {e}")
        raise HTTPException(status_code=500, detail=f"Ошибка при получении статистики: {str(e)}")