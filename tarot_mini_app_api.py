"""
API для Telegram Mini App Tarot Bot.

Этот модуль предоставляет API-маршруты для взаимодействия с мини-приложением Telegram.
"""
import json
import logging
from typing import Optional, List, Dict, Any
from datetime import datetime
from pydantic import BaseModel, Field

from fastapi import APIRouter, Request, HTTPException, Depends, Body
from fastapi.responses import JSONResponse

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Импортируем модели и утилиты
from dynamo_models import UserModel, ReadingModel
from dynamo_tarot_data import get_random_card, get_card_by_id, get_user_reading_history
import dynamo_tarot_data as tarot_data

# Pydantic модели для запросов и ответов
class TelegramUserRequest(BaseModel):
    telegram_id: int

class QuestionRequest(BaseModel):
    telegram_id: int
    question: str

class HistoryRequest(BaseModel):
    telegram_id: int
    limit: Optional[int] = 10

class ProfileUpdateRequest(BaseModel):
    telegram_id: int
    display_name: Optional[str] = None
    gender: Optional[str] = None

class CardResponse(BaseModel):
    id: int
    name: str
    description: str
    upright_meaning: str
    reversed_meaning: str
    image_url: Optional[str] = None
    is_reversed: bool
    position: Optional[str] = None

class DailyCardResponse(BaseModel):
    card: Dict[str, Any]
    is_reversed: bool
    interpretation: str
    reading_id: Optional[str] = None

class ReadingResponse(BaseModel):
    cards: List[Dict[str, Any]]
    interpretation: str
    reading_id: Optional[str] = None

class UserProfileResponse(BaseModel):
    telegram_id: int
    username: Optional[str] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    display_name: Optional[str] = None
    gender: Optional[str] = None
    created_at: Optional[str] = None
    onboarding_completed: bool = False

class HistoryResponse(BaseModel):
    readings: List[Dict[str, Any]]

# Создаем APIRouter для API мини-приложения
mini_app_api = APIRouter(prefix="/api", tags=["Mini App"])

# Обработка ошибок
@mini_app_api.exception_handler(Exception)
async def handle_error(request: Request, exc: Exception):
    logger.error(f"API error: {str(exc)}")
    return JSONResponse(
        status_code=500,
        content={"error": str(exc)}
    )

# Маршрут для получения карты дня
@mini_app_api.post('/tarot/daily', response_model=DailyCardResponse)
async def get_daily_card(user_request: TelegramUserRequest):
    """
    Получение карты дня для пользователя.

    Returns:
        JSON с данными карты и интерпретацией
    """
    try:
        telegram_id = user_request.telegram_id

        # Проверяем, можно ли пользователю получить карту
        try:
            user = UserModel.get(telegram_id)
            if not user.can_read_daily:
                return JSONResponse(
                    status_code=200,
                    content={"error": "daily_unavailable"}
                )
        except UserModel.DoesNotExist:
            # Создаем пользователя, если его нет
            user = UserModel(telegram_id=telegram_id)
            user.save()

        # Получаем карту дня
        daily_card = tarot_data.get_daily_card(telegram_id)

        if not daily_card:
            raise HTTPException(
                status_code=500,
                detail="Не удалось получить карту дня"
            )

        # Формируем ответ
        meaning = daily_card['card']['reversed_meaning'] if daily_card['is_reversed'] else daily_card['card']['upright_meaning']

        return {
            "card": daily_card['card'],
            "is_reversed": daily_card['is_reversed'],
            "interpretation": f"Карта дня: {daily_card['card']['name']}\n\n{meaning}",
            "reading_id": daily_card.get('reading_id')
        }

    except Exception as e:
        logger.error(f"Ошибка при получении карты дня: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Внутренняя ошибка сервера: {str(e)}"
        )

# Маршрут для расклада из трех карт
@mini_app_api.post('/tarot/three-card', response_model=ReadingResponse)
async def get_three_card_spread(question_request: QuestionRequest):
    """
    Выполнение расклада из трех карт.

    Returns:
        JSON с данными карт и интерпретацией
    """
    try:
        telegram_id = question_request.telegram_id
        question = question_request.question

        # Получаем или создаем пользователя
        try:
            user = UserModel.get(telegram_id)
        except UserModel.DoesNotExist:
            # Создаем пользователя, если его нет
            user = UserModel(telegram_id=telegram_id)
            user.save()

        # Получаем карты для расклада
        cards = []
        positions = ['past', 'present', 'future']

        for i in range(3):
            card, is_reversed = get_random_card()
            if card:
                cards.append({
                    'card_id': card['id'],
                    'name': card['name'],
                    'description': card['description'],
                    'upright_meaning': card['upright_meaning'],
                    'reversed_meaning': card['reversed_meaning'],
                    'image_url': card['image_url'],
                    'is_reversed': is_reversed,
                    'position': positions[i]
                })

        if len(cards) != 3:
            raise HTTPException(
                status_code=500,
                detail="Не удалось получить карты для расклада"
            )

        # Создаем интерпретацию
        interpretation = f"Расклад из трех карт:\n\n"

        for i, card in enumerate(cards):
            meaning = card['reversed_meaning'] if card['is_reversed'] else card['upright_meaning']
            position_name = "Прошлое" if i == 0 else "Настоящее" if i == 1 else "Будущее"
            interpretation += f"{position_name}: {card['name']} {'(перевернута)' if card['is_reversed'] else ''}\n{meaning}\n\n"

        # Создаем запись в истории
        cards_data = [{
            'card_id': card['card_id'],
            'name': card['name'],
            'position': card['position'],
            'is_reversed': card['is_reversed']
        } for card in cards]

        reading = ReadingModel.create_reading(
            telegram_id=telegram_id,
            layout_type='three',
            cards=cards_data,
            question=question,
            interpretation=interpretation
        )

        return {
            "cards": cards,
            "interpretation": interpretation,
            "reading_id": reading.id if reading else None
        }

    except Exception as e:
        logger.error(f"Ошибка при выполнении расклада из трех карт: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Внутренняя ошибка сервера: {str(e)}"
        )

# Маршрут для расклада "Кельтский крест"
@mini_app_api.post('/tarot/celtic-cross', response_model=ReadingResponse)
async def get_celtic_cross(question_request: QuestionRequest):
    """
    Выполнение расклада "Кельтский крест".

    Returns:
        JSON с данными карт и интерпретацией
    """
    try:
        telegram_id = question_request.telegram_id
        question = question_request.question

        # Получаем или создаем пользователя
        try:
            user = UserModel.get(telegram_id)
        except UserModel.DoesNotExist:
            # Создаем пользователя, если его нет
            user = UserModel(telegram_id=telegram_id)
            user.save()

        # Получаем карты для расклада
        cards = []
        positions = [
            'current', 'cross', 'below', 'behind', 'crown', 
            'ahead', 'self', 'environ', 'hopes', 'outcome'
        ]

        for i in range(10):
            card, is_reversed = get_random_card()
            if card:
                cards.append({
                    'card_id': card['id'],
                    'name': card['name'],
                    'description': card['description'],
                    'upright_meaning': card['upright_meaning'],
                    'reversed_meaning': card['reversed_meaning'],
                    'image_url': card['image_url'],
                    'is_reversed': is_reversed,
                    'position': positions[i]
                })

        if len(cards) != 10:
            raise HTTPException(
                status_code=500,
                detail="Не удалось получить карты для расклада"
            )

        # Создаем интерпретацию
        position_names = [
            'Текущая ситуация', 'Препятствие', 'Основание', 'Прошлое',
            'Возможное будущее', 'Ближайшее будущее', 'Вы сами', 
            'Внешние влияния', 'Надежды и страхи', 'Итог'
        ]

        interpretation = f"Кельтский крест на вопрос: \"{question}\"\n\n"

        for i, card in enumerate(cards):
            meaning = card['reversed_meaning'] if card['is_reversed'] else card['upright_meaning']
            interpretation += f"{i+1}. {position_names[i]}: {card['name']} {'(перевернута)' if card['is_reversed'] else ''}\n{meaning}\n\n"

        # Создаем запись в истории
        cards_data = [{
            'card_id': card['card_id'],
            'name': card['name'],
            'position': card['position'],
            'is_reversed': card['is_reversed']
        } for card in cards]

        reading = ReadingModel.create_reading(
            telegram_id=telegram_id,
            layout_type='celtic',
            cards=cards_data,
            question=question,
            interpretation=interpretation
        )

        return {
            "cards": cards,
            "interpretation": interpretation,
            "reading_id": reading.id if reading else None
        }

    except Exception as e:
        logger.error(f"Ошибка при выполнении расклада 'Кельтский крест': {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Внутренняя ошибка сервера: {str(e)}"
        )

# Маршрут для получения профиля пользователя
@mini_app_api.post('/user/profile', response_model=UserProfileResponse)
async def get_user_profile(user_request: TelegramUserRequest):
    """
    Получение профиля пользователя.

    Returns:
        JSON с данными профиля
    """
    try:
        telegram_id = user_request.telegram_id

        # Получаем или создаем пользователя
        try:
            user = UserModel.get(telegram_id)
        except UserModel.DoesNotExist:
            # Создаем пользователя, если его нет
            user = UserModel(telegram_id=telegram_id)
            user.save()

        # Формируем ответ
        return {
            "telegram_id": user.telegram_id,
            "username": user.username,
            "first_name": user.first_name,
            "last_name": user.last_name,
            "display_name": user.display_name,
            "gender": user.gender,
            "created_at": str(user.created_at) if user.created_at else None,
            "onboarding_completed": user.onboarding_completed
        }

    except Exception as e:
        logger.error(f"Ошибка при получении профиля пользователя: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Внутренняя ошибка сервера: {str(e)}"
        )

# Маршрут для обновления профиля пользователя
@mini_app_api.post('/user/update-profile', response_model=UserProfileResponse)
async def update_user_profile(profile_update: ProfileUpdateRequest):
    """
    Обновление профиля пользователя.

    Returns:
        JSON с обновленными данными профиля
    """
    try:
        telegram_id = profile_update.telegram_id
        display_name = profile_update.display_name
        gender = profile_update.gender

        # Получаем пользователя
        try:
            user = UserModel.get(telegram_id)
        except UserModel.DoesNotExist:
            raise HTTPException(
                status_code=404,
                detail="Пользователь не найден"
            )

        # Обновляем данные
        if display_name is not None:
            user.display_name = display_name

        if gender is not None:
            user.gender = gender

        # Отмечаем, что онбординг завершен
        user.onboarding_completed = True

        # Сохраняем изменения
        user.save()

        # Формируем ответ
        return {
            "telegram_id": user.telegram_id,
            "username": user.username,
            "first_name": user.first_name,
            "last_name": user.last_name,
            "display_name": user.display_name,
            "gender": user.gender,
            "created_at": str(user.created_at) if user.created_at else None,
            "onboarding_completed": user.onboarding_completed
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Ошибка при обновлении профиля пользователя: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Внутренняя ошибка сервера: {str(e)}"
        )

# Маршрут для получения истории раскладов
@mini_app_api.post('/tarot/history', response_model=HistoryResponse)
async def get_history(history_request: HistoryRequest):
    """
    Получение истории раскладов пользователя.

    Returns:
        JSON с историей раскладов
    """
    try:
        telegram_id = history_request.telegram_id
        limit = history_request.limit

        # Получаем историю
        readings = get_user_reading_history(telegram_id, limit)

        return {
            "readings": readings
        }

    except Exception as e:
        logger.error(f"Ошибка при получении истории раскладов: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Внутренняя ошибка сервера: {str(e)}"
        )
