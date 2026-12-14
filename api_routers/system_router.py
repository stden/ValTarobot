"""
Router for system API endpoints.
This module provides API endpoints for system health checks.
"""
import logging
from datetime import datetime

from fastapi import APIRouter, HTTPException

from dynamo_models import BotTextModel

# Setup logging
logger = logging.getLogger(__name__)

# Create router
router = APIRouter(tags=["System"])

# Endpoints
@router.get("/health")
async def health_check():
    """Проверка работоспособности API."""
    try:
        # Проверяем подключение к DynamoDB
        tables_ok = False
        try:
            # Проверяем доступность хотя бы одной таблицы
            for _ in BotTextModel.scan(limit=1):
                tables_ok = True
                break
        except Exception:
            tables_ok = False

        return {
            "status": "ok" if tables_ok else "degraded",
            "timestamp": datetime.now().isoformat(),
            "database": "connected" if tables_ok else "disconnected",
            "message": "API работает нормально" if tables_ok else "Проблемы с базой данных"
        }
    except Exception as e:
        logger.error(f"Ошибка при проверке работоспособности: {e}")
        return {
            "status": "error",
            "timestamp": datetime.now().isoformat(),
            "message": f"Ошибка: {str(e)}"
        }