"""
API для аналитики использования Tarot Bot.
Предоставляет данные о популярности карт, активности пользователей,
и других метриках для анализа эффективности бота.
"""

import logging
from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, HTTPException, Query, Path, status
from pydantic import BaseModel, Field

# Импортируем модели DynamoDB
from dynamo_models import (
    UserModel, ReadingModel, CardModel
)

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Создаем роутер
router = APIRouter(prefix="/api/analytics", tags=["Analytics"])

# Модели данных
class TimeRange(BaseModel):
    """Модель для указания временного диапазона."""
    start_date: Optional[datetime] = Field(None, description="Начальная дата диапазона")
    end_date: Optional[datetime] = Field(None, description="Конечная дата диапазона")
    days: Optional[int] = Field(None, description="Количество дней от текущей даты")

class CardUsageStats(BaseModel):
    """Модель для статистики использования карт."""
    card_id: str = Field(..., description="Идентификатор карты")
    card_name: str = Field(..., description="Название карты")
    usage_count: int = Field(..., description="Количество использований")
    percentage: float = Field(..., description="Процент от общего числа")

class UserActivityStats(BaseModel):
    """Модель для статистики активности пользователей."""
    total_users: int = Field(..., description="Общее количество пользователей")
    active_users: int = Field(..., description="Количество активных пользователей")
    new_users: int = Field(..., description="Количество новых пользователей")
    returning_users: int = Field(..., description="Количество возвращающихся пользователей")
    inactive_users: int = Field(..., description="Количество неактивных пользователей")

class ReadingStats(BaseModel):
    """Модель для статистики чтений Таро."""
    total_readings: int = Field(..., description="Общее количество чтений")
    daily_readings: int = Field(..., description="Количество ежедневных чтений")
    complex_readings: int = Field(..., description="Количество комплексных чтений")
    three_card_readings: int = Field(..., description="Количество чтений 'Три карты'")
    celtic_cross_readings: int = Field(..., description="Количество чтений 'Кельтский крест'")
    paid_readings: int = Field(..., description="Количество платных чтений")

class CardPopularity(BaseModel):
    """Модель для популярности карт."""
    most_popular: List[CardUsageStats] = Field(..., description="Самые популярные карты")
    least_popular: List[CardUsageStats] = Field(..., description="Наименее популярные карты")

class DailyStats(BaseModel):
    """Модель для ежедневной статистики."""
    date: datetime = Field(..., description="Дата")
    new_users: int = Field(..., description="Новые пользователи")
    active_users: int = Field(..., description="Активные пользователи")
    total_readings: int = Field(..., description="Всего чтений")
    paid_readings: int = Field(..., description="Платные чтения")

class AnalyticsDashboard(BaseModel):
    """Модель для дашборда аналитики."""
    user_stats: UserActivityStats = Field(..., description="Статистика пользователей")
    reading_stats: ReadingStats = Field(..., description="Статистика чтений")
    card_popularity: CardPopularity = Field(..., description="Популярность карт")
    daily_stats: List[DailyStats] = Field(..., description="Ежедневная статистика")

# Helper functions
def _safe_parse_date(date_value) -> Optional[datetime]:
    """
    Безопасно преобразует значение даты в datetime.
    
    Args:
        date_value: Значение даты (строка или datetime)
        
    Returns:
        Optional[datetime]: Объект datetime или None в случае ошибки
    """
    if not date_value:
        return None
        
    try:
        if isinstance(date_value, datetime):
            # Убираем информацию о часовом поясе, если она присутствует
            if date_value.tzinfo is not None:
                return date_value.replace(tzinfo=None)
            return date_value
        elif isinstance(date_value, str):
            dt = datetime.fromisoformat(date_value)
            # Убираем информацию о часовом поясе, если она присутствует
            if dt.tzinfo is not None:
                return dt.replace(tzinfo=None)
            return dt
        else:
            logger.warning(f"Неизвестный тип даты: {type(date_value)}")
            return None
    except Exception as e:
        logger.warning(f"Ошибка при преобразовании даты: {e}")
        return None

def _parse_time_range(
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    days: Optional[int] = None
) -> tuple:
    """
    Парсит временной диапазон из параметров запроса.
    
    Args:
        start_date: Начальная дата диапазона
        end_date: Конечная дата диапазона
        days: Количество дней от текущей даты
        
    Returns:
        tuple: (start_date, end_date)
    """
    now = datetime.utcnow()
    
    if days is not None:
        start_date = now - timedelta(days=days)
        end_date = now
    elif start_date is not None and end_date is None:
        end_date = now
    elif start_date is None and end_date is not None:
        start_date = end_date - timedelta(days=30)  # По умолчанию 30 дней
    elif start_date is None and end_date is None:
        # По умолчанию последние 30 дней
        start_date = now - timedelta(days=30)
        end_date = now
    
    return start_date, end_date

# API endpoints
@router.get("/dashboard", response_model=AnalyticsDashboard)
async def get_analytics_dashboard(
    start_date: Optional[datetime] = Query(None, description="Начальная дата"),
    end_date: Optional[datetime] = Query(None, description="Конечная дата"),
    days: Optional[int] = Query(None, description="Количество дней от текущей даты"),
):
    """
    Получает основной дашборд аналитики.
    
    Args:
        start_date: Начальная дата диапазона
        end_date: Конечная дата диапазона
        days: Количество дней от текущей даты
        
    Returns:
        AnalyticsDashboard: Дашборд аналитики
    """
    try:
        # Определяем временной диапазон
        start, end = _parse_time_range(start_date, end_date, days)
        logger.info(f"Запрос дашборда аналитики за период {start} - {end}")
        
        # Получаем данные из DynamoDB
        users = list(UserModel.scan())
        readings = list(ReadingModel.scan())
        cards = list(CardModel.scan())
        
        # Фильтруем данные по временному диапазону
        filtered_readings = []
        for r in readings:
            if hasattr(r, 'created_at') and r.created_at:
                created_dt = _safe_parse_date(r.created_at)
                if created_dt and start <= created_dt <= end:
                    filtered_readings.append(r)
        
        # Статистика пользователей
        total_users = len(users)
        # Пользователи с чтениями в указанном периоде
        active_telegram_ids = set(r.telegram_id for r in filtered_readings)
        active_users = len(active_telegram_ids)
        
        # Новые пользователи в указанном периоде
        new_users = 0
        for u in users:
            if hasattr(u, 'created_at') and u.created_at:
                created_dt = _safe_parse_date(u.created_at)
                if created_dt and start <= created_dt <= end:
                    new_users += 1
        
        # Возвращающиеся пользователи (с чтениями до начала периода)
        returning_users = 0
        for r in readings:
            if (r.telegram_id in active_telegram_ids and 
                hasattr(r, 'created_at') and r.created_at):
                created_dt = _safe_parse_date(r.created_at)
                if created_dt and created_dt < start:
                    returning_users += 1
        
        # Неактивные пользователи (без чтений в указанном периоде)
        inactive_users = total_users - active_users
        
        # Статистика чтений
        total_readings = len(filtered_readings)
        daily_readings = sum(
            1 for r in filtered_readings 
            if hasattr(r, 'layout_type') and r.layout_type == 'daily'
        )
        complex_readings = sum(
            1 for r in filtered_readings 
            if hasattr(r, 'layout_type') and r.layout_type == 'complex'
        )
        three_card_readings = sum(
            1 for r in filtered_readings 
            if hasattr(r, 'layout_type') and r.layout_type == 'three_card'
        )
        celtic_cross_readings = sum(
            1 for r in filtered_readings 
            if hasattr(r, 'layout_type') and r.layout_type == 'celtic_cross'
        )
        paid_readings = sum(
            1 for r in filtered_readings 
            if hasattr(r, 'is_paid') and r.is_paid
        )
        
        # Популярность карт
        card_usage = {}
        for reading in filtered_readings:
            if hasattr(reading, 'cards') and reading.cards:
                for card in reading.cards:
                    card_id = card.get('id')
                    if card_id:
                        if card_id not in card_usage:
                            card_usage[card_id] = 0
                        card_usage[card_id] += 1
        
        # Сортируем карты по популярности
        sorted_cards = sorted(
            [(card_id, count) for card_id, count in card_usage.items()],
            key=lambda x: x[1],
            reverse=True
        )
        
        # Создаем статистику популярности карт
        card_stats = []
        for card_id, count in sorted_cards:
            card = next((c for c in cards if c.id == card_id), None)
            if card:
                card_stats.append(CardUsageStats(
                    card_id=card_id,
                    card_name=card.name,
                    usage_count=count,
                    percentage=count / total_readings * 100 if total_readings > 0 else 0
                ))
        
        # Ежедневная статистика
        daily_stats = []
        current_date = start
        while current_date <= end:
            next_date = current_date + timedelta(days=1)
            
            # Фильтруем чтения для текущего дня
            day_readings = []
            for r in readings:
                if hasattr(r, 'created_at') and r.created_at:
                    created_dt = _safe_parse_date(r.created_at)
                    if created_dt and current_date <= created_dt < next_date:
                        day_readings.append(r)
            
            # Новые пользователи за день
            day_new_users = 0
            for u in users:
                if hasattr(u, 'created_at') and u.created_at:
                    created_dt = _safe_parse_date(u.created_at)
                    if created_dt and current_date <= created_dt < next_date:
                        day_new_users += 1
            
            day_active_users = len(set(r.telegram_id for r in day_readings))
            day_total_readings = len(day_readings)
            day_paid_readings = sum(
                1 for r in day_readings 
                if hasattr(r, 'is_paid') and r.is_paid
            )
            
            daily_stats.append(DailyStats(
                date=current_date,
                new_users=day_new_users,
                active_users=day_active_users,
                total_readings=day_total_readings,
                paid_readings=day_paid_readings
            ))
            
            current_date = next_date
        
        # Формируем итоговый дашборд
        dashboard = AnalyticsDashboard(
            user_stats=UserActivityStats(
                total_users=total_users,
                active_users=active_users,
                new_users=new_users,
                returning_users=returning_users,
                inactive_users=inactive_users
            ),
            reading_stats=ReadingStats(
                total_readings=total_readings,
                daily_readings=daily_readings,
                complex_readings=complex_readings,
                three_card_readings=three_card_readings,
                celtic_cross_readings=celtic_cross_readings,
                paid_readings=paid_readings
            ),
            card_popularity=CardPopularity(
                most_popular=card_stats[:10],  # Топ-10 популярных карт
                least_popular=card_stats[-10:][::-1] if len(card_stats) >= 10 else []  # 10 наименее популярных
            ),
            daily_stats=daily_stats
        )
        
        return dashboard
    
    except Exception as e:
        logger.error(f"Ошибка при получении дашборда аналитики: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Внутренняя ошибка сервера: {str(e)}"
        )

@router.get("/users", response_model=UserActivityStats)
async def get_user_statistics(
    start_date: Optional[datetime] = Query(None, description="Начальная дата"),
    end_date: Optional[datetime] = Query(None, description="Конечная дата"),
    days: Optional[int] = Query(None, description="Количество дней от текущей даты"),
):
    """
    Получает статистику пользователей.
    
    Args:
        start_date: Начальная дата диапазона
        end_date: Конечная дата диапазона
        days: Количество дней от текущей даты
        
    Returns:
        UserActivityStats: Статистика пользователей
    """
    try:
        # Определяем временной диапазон
        start, end = _parse_time_range(start_date, end_date, days)
        logger.info(f"Запрос статистики пользователей за период {start} - {end}")
        
        # Получаем данные из DynamoDB
        users = list(UserModel.scan())
        readings = list(ReadingModel.scan())
        
        # Фильтруем данные по временному диапазону
        filtered_readings = []
        for r in readings:
            if hasattr(r, 'created_at') and r.created_at:
                created_dt = _safe_parse_date(r.created_at)
                if created_dt and start <= created_dt <= end:
                    filtered_readings.append(r)
        
        # Статистика пользователей
        total_users = len(users)
        # Пользователи с чтениями в указанном периоде
        active_telegram_ids = set(r.telegram_id for r in filtered_readings)
        active_users = len(active_telegram_ids)
        
        # Новые пользователи в указанном периоде
        new_users = 0
        for u in users:
            if hasattr(u, 'created_at') and u.created_at:
                created_dt = _safe_parse_date(u.created_at)
                if created_dt and start <= created_dt <= end:
                    new_users += 1
        
        # Возвращающиеся пользователи (с чтениями до начала периода)
        returning_users = 0
        for r in readings:
            if (r.telegram_id in active_telegram_ids and 
                hasattr(r, 'created_at') and r.created_at):
                created_dt = _safe_parse_date(r.created_at)
                if created_dt and created_dt < start:
                    returning_users += 1
        
        # Неактивные пользователи (без чтений в указанном периоде)
        inactive_users = total_users - active_users
        
        return UserActivityStats(
            total_users=total_users,
            active_users=active_users,
            new_users=new_users,
            returning_users=returning_users,
            inactive_users=inactive_users
        )
    
    except Exception as e:
        logger.error(f"Ошибка при получении статистики пользователей: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Внутренняя ошибка сервера: {str(e)}"
        )

@router.get("/readings", response_model=ReadingStats)
async def get_reading_statistics(
    start_date: Optional[datetime] = Query(None, description="Начальная дата"),
    end_date: Optional[datetime] = Query(None, description="Конечная дата"),
    days: Optional[int] = Query(None, description="Количество дней от текущей даты"),
):
    """
    Получает статистику чтений.
    
    Args:
        start_date: Начальная дата диапазона
        end_date: Конечная дата диапазона
        days: Количество дней от текущей даты
        
    Returns:
        ReadingStats: Статистика чтений
    """
    try:
        # Определяем временной диапазон
        start, end = _parse_time_range(start_date, end_date, days)
        logger.info(f"Запрос статистики чтений за период {start} - {end}")
        
        # Получаем данные из DynamoDB
        readings = list(ReadingModel.scan())
        
        # Фильтруем данные по временному диапазону
        filtered_readings = []
        for r in readings:
            if hasattr(r, 'created_at') and r.created_at:
                created_dt = _safe_parse_date(r.created_at)
                if created_dt and start <= created_dt <= end:
                    filtered_readings.append(r)
        
        # Статистика чтений
        total_readings = len(filtered_readings)
        daily_readings = sum(
            1 for r in filtered_readings 
            if hasattr(r, 'layout_type') and r.layout_type == 'daily'
        )
        complex_readings = sum(
            1 for r in filtered_readings 
            if hasattr(r, 'layout_type') and r.layout_type == 'complex'
        )
        three_card_readings = sum(
            1 for r in filtered_readings 
            if hasattr(r, 'layout_type') and r.layout_type == 'three_card'
        )
        celtic_cross_readings = sum(
            1 for r in filtered_readings 
            if hasattr(r, 'layout_type') and r.layout_type == 'celtic_cross'
        )
        paid_readings = sum(
            1 for r in filtered_readings 
            if hasattr(r, 'is_paid') and r.is_paid
        )
        
        return ReadingStats(
            total_readings=total_readings,
            daily_readings=daily_readings,
            complex_readings=complex_readings,
            three_card_readings=three_card_readings,
            celtic_cross_readings=celtic_cross_readings,
            paid_readings=paid_readings
        )
    
    except Exception as e:
        logger.error(f"Ошибка при получении статистики чтений: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Внутренняя ошибка сервера: {str(e)}"
        )

@router.get("/cards", response_model=CardPopularity)
async def get_card_popularity(
    start_date: Optional[datetime] = Query(None, description="Начальная дата"),
    end_date: Optional[datetime] = Query(None, description="Конечная дата"),
    days: Optional[int] = Query(None, description="Количество дней от текущей даты"),
    limit: int = Query(10, description="Количество карт в списке", ge=1, le=100),
):
    """
    Получает статистику популярности карт.
    
    Args:
        start_date: Начальная дата диапазона
        end_date: Конечная дата диапазона
        days: Количество дней от текущей даты
        limit: Количество карт в списке
        
    Returns:
        CardPopularity: Популярность карт
    """
    try:
        # Определяем временной диапазон
        start, end = _parse_time_range(start_date, end_date, days)
        logger.info(f"Запрос статистики популярности карт за период {start} - {end}")
        
        # Получаем данные из DynamoDB
        readings = list(ReadingModel.scan())
        cards = list(CardModel.scan())
        
        # Фильтруем данные по временному диапазону
        filtered_readings = []
        for r in readings:
            if hasattr(r, 'created_at') and r.created_at:
                created_dt = _safe_parse_date(r.created_at)
                if created_dt and start <= created_dt <= end:
                    filtered_readings.append(r)
        
        # Популярность карт
        card_usage = {}
        for reading in filtered_readings:
            if hasattr(reading, 'cards') and reading.cards:
                for card in reading.cards:
                    card_id = card.get('id')
                    if card_id:
                        if card_id not in card_usage:
                            card_usage[card_id] = 0
                        card_usage[card_id] += 1
        
        # Сортируем карты по популярности
        sorted_cards = sorted(
            [(card_id, count) for card_id, count in card_usage.items()],
            key=lambda x: x[1],
            reverse=True
        )
        
        # Создаем статистику популярности карт
        total_readings = len(filtered_readings)
        card_stats = []
        for card_id, count in sorted_cards:
            card = next((c for c in cards if c.id == card_id), None)
            if card:
                card_stats.append(CardUsageStats(
                    card_id=card_id,
                    card_name=card.name,
                    usage_count=count,
                    percentage=count / total_readings * 100 if total_readings > 0 else 0
                ))
        
        return CardPopularity(
            most_popular=card_stats[:limit],
            least_popular=card_stats[-limit:][::-1] if len(card_stats) >= limit else []
        )
    
    except Exception as e:
        logger.error(f"Ошибка при получении статистики популярности карт: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Внутренняя ошибка сервера: {str(e)}"
        )

@router.get("/daily", response_model=List[DailyStats])
async def get_daily_statistics(
    start_date: Optional[datetime] = Query(None, description="Начальная дата"),
    end_date: Optional[datetime] = Query(None, description="Конечная дата"),
    days: Optional[int] = Query(None, description="Количество дней от текущей даты"),
):
    """
    Получает ежедневную статистику.
    
    Args:
        start_date: Начальная дата диапазона
        end_date: Конечная дата диапазона
        days: Количество дней от текущей даты
        
    Returns:
        List[DailyStats]: Ежедневная статистика
    """
    try:
        # Определяем временной диапазон
        start, end = _parse_time_range(start_date, end_date, days)
        logger.info(f"Запрос ежедневной статистики за период {start} - {end}")
        
        # Получаем данные из DynamoDB
        users = list(UserModel.scan())
        readings = list(ReadingModel.scan())
        
        # Ежедневная статистика
        daily_stats = []
        current_date = start
        while current_date <= end:
            next_date = current_date + timedelta(days=1)
            
            # Фильтруем чтения для текущего дня
            day_readings = []
            for r in readings:
                if hasattr(r, 'created_at') and r.created_at:
                    created_dt = _safe_parse_date(r.created_at)
                    if created_dt and current_date <= created_dt < next_date:
                        day_readings.append(r)
            
            # Новые пользователи за день
            day_new_users = 0
            for u in users:
                if hasattr(u, 'created_at') and u.created_at:
                    created_dt = _safe_parse_date(u.created_at)
                    if created_dt and current_date <= created_dt < next_date:
                        day_new_users += 1
            
            day_active_users = len(set(r.telegram_id for r in day_readings))
            day_total_readings = len(day_readings)
            day_paid_readings = sum(
                1 for r in day_readings 
                if hasattr(r, 'is_paid') and r.is_paid
            )
            
            daily_stats.append(DailyStats(
                date=current_date,
                new_users=day_new_users,
                active_users=day_active_users,
                total_readings=day_total_readings,
                paid_readings=day_paid_readings
            ))
            
            current_date = next_date
        
        return daily_stats
    
    except Exception as e:
        logger.error(f"Ошибка при получении ежедневной статистики: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Внутренняя ошибка сервера: {str(e)}"
        )